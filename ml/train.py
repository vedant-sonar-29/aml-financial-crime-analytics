"""Train, evaluate, track, and register AMLSim account-ranking models with MLflow."""
from __future__ import annotations

import argparse
import inspect
import json
import math
import os
import subprocess
from pathlib import Path
from typing import Any

import mlflow
import mlflow.sklearn
import numpy as np
import pandas as pd
from mlflow import MlflowClient
from mlflow.models import infer_signature
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from ml.features import DEFAULT_DATA_DIR, FEATURE_COLS, build_account_features

DEFAULT_EXPERIMENT = "aml-account-risk-ranking"
DEFAULT_MODEL_NAME = "aml-account-risk-model"
DEFAULT_SEED = 42
DEFAULT_SPLITS = 5


def build_candidate_models(seed: int = DEFAULT_SEED) -> dict[str, tuple[Pipeline, dict[str, Any]]]:
    """Return candidate scikit-learn pipelines and their logged hyperparameters."""
    return {
        "logistic_regression": (
            Pipeline(
                [
                    ("imputer", SimpleImputer(strategy="median")),
                    ("scale", StandardScaler()),
                    (
                        "model",
                        LogisticRegression(
                            class_weight="balanced", max_iter=2000, random_state=seed
                        ),
                    ),
                ]
            ),
            {
                "model_family": "LogisticRegression",
                "class_weight": "balanced",
                "max_iter": 2000,
                "imputer_strategy": "median",
                "scaler": "StandardScaler",
            },
        ),
        "random_forest": (
            Pipeline(
                [
                    ("imputer", SimpleImputer(strategy="median")),
                    (
                        "model",
                        RandomForestClassifier(
                            n_estimators=300,
                            class_weight="balanced",
                            min_samples_leaf=3,
                            random_state=seed,
                            n_jobs=1,
                        ),
                    ),
                ]
            ),
            {
                "model_family": "RandomForestClassifier",
                "n_estimators": 300,
                "class_weight": "balanced",
                "min_samples_leaf": 3,
                "imputer_strategy": "median",
                "scaler": "none",
            },
        ),
    }


def _queue_metrics(y: pd.Series, oof_scores: np.ndarray, capacities: tuple[float, ...] = (0.05, 0.20)) -> dict[str, float]:
    """Compute top-k review queue coverage and precision from out-of-fold scores."""
    ranked = pd.DataFrame({"label": y.to_numpy(), "score": oof_scores}).sort_values(
        "score", ascending=False
    )
    total_pos = int(ranked["label"].sum())
    metrics: dict[str, float] = {}
    for cap in capacities:
        n_review = max(1, math.ceil(len(ranked) * cap))
        found = int(ranked.iloc[:n_review]["label"].sum())
        pct = int(round(cap * 100))
        metrics[f"top{pct}pct_accounts_reviewed"] = float(n_review)
        metrics[f"top{pct}pct_suspicious_found"] = float(found)
        metrics[f"top{pct}pct_coverage"] = float(found / total_pos) if total_pos else 0.0
        metrics[f"top{pct}pct_precision"] = float(found / n_review)
    return metrics


def _git_commit_sha(repo_root: Path) -> str:
    try:
        return (
            subprocess.check_output(
                ["git", "rev-parse", "--short", "HEAD"],
                cwd=repo_root,
                stderr=subprocess.DEVNULL,
                text=True,
            )
            .strip()
        )
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def configure_mlflow(
    tracking_uri: str | None = None,
    experiment_name: str = DEFAULT_EXPERIMENT,
    base_dir: Path | None = None,
) -> tuple[str, str]:
    """Configure MLflow tracking URI and experiment, returning (uri, experiment_id)."""
    root = Path(base_dir) if base_dir is not None else Path.cwd().resolve()
    env_uri = tracking_uri or os.environ.get("MLFLOW_TRACKING_URI")
    if env_uri:
        uri = env_uri
    else:
        db_path = (root / "mlflow.db").resolve()
        uri = f"sqlite:///{db_path.as_posix()}"

    mlflow.set_tracking_uri(uri)
    client = MlflowClient(tracking_uri=uri)
    exp = client.get_experiment_by_name(experiment_name)
    if exp is None:
        artifact_root = (root / "mlartifacts").resolve().as_uri()
        exp_id = client.create_experiment(experiment_name, artifact_location=artifact_root)
    else:
        exp_id = exp.experiment_id
    mlflow.set_experiment(experiment_name)
    return uri, exp_id


def train_and_track(
    data_dir: Path | str | None = None,
    tracking_uri: str | None = None,
    experiment_name: str = DEFAULT_EXPERIMENT,
    registered_model_name: str = DEFAULT_MODEL_NAME,
    register_models: bool = True,
    seed: int = DEFAULT_SEED,
    n_splits: int = DEFAULT_SPLITS,
    base_dir: Path | None = None,
) -> pd.DataFrame:
    """Train candidate AML models, log CV/queue metrics to MLflow, and register versions."""
    repo_root = Path(__file__).resolve().parents[1]
    sample_dir = Path(data_dir) if data_dir is not None else DEFAULT_DATA_DIR
    uri, _ = configure_mlflow(
        tracking_uri=tracking_uri,
        experiment_name=experiment_name,
        base_dir=base_dir or repo_root,
    )
    client = MlflowClient(tracking_uri=uri)

    _, X, y = build_account_features(sample_dir)
    cv = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=seed)
    scoring = {
        "roc_auc": "roc_auc",
        "pr_auc": "average_precision",
        "precision": "precision",
        "recall": "recall",
    }
    git_sha = _git_commit_sha(repo_root)
    input_example = X.head(5)

    results: list[dict[str, Any]] = []
    for model_key, (pipeline, hyperparams) in build_candidate_models(seed=seed).items():
        with mlflow.start_run(run_name=model_key) as run:
            mlflow.set_tags(
                {
                    "dataset": "AMLSim-sample",
                    "prediction_unit": "account",
                    "target": "prior_sar_count",
                    "git_commit": git_sha,
                    "candidate": model_key,
                }
            )
            mlflow.log_params(
                {
                    **hyperparams,
                    "n_splits": n_splits,
                    "seed": seed,
                    "n_accounts": len(X),
                    "n_positives": int(y.sum()),
                    "n_features": len(FEATURE_COLS),
                }
            )

            cv_res = cross_validate(pipeline, X, y, cv=cv, scoring=scoring, n_jobs=1)
            metrics: dict[str, float] = {}
            for metric_name in scoring:
                values = cv_res[f"test_{metric_name}"]
                metrics[f"cv_{metric_name}_mean"] = float(np.mean(values))
                metrics[f"cv_{metric_name}_std"] = float(np.std(values))

            oof_scores = cross_val_predict(
                pipeline, X, y, cv=cv, method="predict_proba", n_jobs=1
            )[:, 1]
            metrics.update(_queue_metrics(y, oof_scores))
            mlflow.log_metrics(metrics)

            fitted = clone(pipeline).fit(X, y)
            probs = fitted.predict_proba(input_example)[:, 1]
            signature = infer_signature(input_example, probs)

            mlflow.log_dict(
                {"feature_cols": FEATURE_COLS, "metrics": metrics},
                "evaluation_summary.json",
            )

            reg_name = registered_model_name if register_models else None
            log_kwargs: dict[str, Any] = {
                "sk_model": fitted,
                "signature": signature,
                "input_example": input_example,
                "registered_model_name": reg_name,
                "serialization_format": mlflow.sklearn.SERIALIZATION_FORMAT_CLOUDPICKLE,
            }
            if "name" in inspect.signature(mlflow.sklearn.log_model).parameters:
                log_kwargs["name"] = "model"
            else:
                log_kwargs["artifact_path"] = "model"
            model_info = mlflow.sklearn.log_model(**log_kwargs)

            version = getattr(model_info, "registered_model_version", None)
            if version is not None:
                client.set_model_version_tag(
                    registered_model_name,
                    str(version),
                    "cv_roc_auc_mean",
                    f"{metrics['cv_roc_auc_mean']:.4f}",
                )
                client.set_model_version_tag(
                    registered_model_name,
                    str(version),
                    "candidate",
                    model_key,
                )

            results.append(
                {
                    "candidate": model_key,
                    "run_id": run.info.run_id,
                    "model_version": str(version) if version is not None else None,
                    "cv_roc_auc_mean": metrics["cv_roc_auc_mean"],
                    "cv_pr_auc_mean": metrics["cv_pr_auc_mean"],
                    "top5pct_coverage": metrics["top5pct_coverage"],
                    "top20pct_coverage": metrics["top20pct_coverage"],
                }
            )

    summary = pd.DataFrame(results).sort_values("cv_roc_auc_mean", ascending=False).reset_index(drop=True)
    if register_models and not summary.empty and summary.loc[0, "model_version"] is not None:
        champion_version = str(summary.loc[0, "model_version"])
        client.set_registered_model_alias(registered_model_name, "champion", champion_version)
        summary["alias"] = ["champion" if i == 0 else "candidate" for i in range(len(summary))]

    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Train AML account risk models and log to MLflow.")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--tracking-uri", type=str, default=None)
    parser.add_argument("--experiment-name", type=str, default=DEFAULT_EXPERIMENT)
    parser.add_argument("--model-name", type=str, default=DEFAULT_MODEL_NAME)
    parser.add_argument("--no-register", action="store_true", help="Skip Model Registry registration.")
    parser.add_argument("--output-json", type=Path, default=None, help="Optional path to write summary JSON.")
    args = parser.parse_args()

    summary = train_and_track(
        data_dir=args.data_dir,
        tracking_uri=args.tracking_uri,
        experiment_name=args.experiment_name,
        registered_model_name=args.model_name,
        register_models=not args.no_register,
    )
    print(summary.to_string(index=False))
    if args.output_json is not None:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(
            json.dumps(summary.to_dict(orient="records"), indent=2), encoding="utf-8"
        )


if __name__ == "__main__":
    main()

