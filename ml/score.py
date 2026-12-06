"""Score AMLSim accounts using a registered MLflow model version or alias."""
from __future__ import annotations

import argparse
from pathlib import Path

import mlflow
import mlflow.sklearn
import pandas as pd

from ml.features import DEFAULT_DATA_DIR, build_account_features
from ml.train import DEFAULT_MODEL_NAME, configure_mlflow


def score_accounts(
    data_dir: Path | str | None = None,
    tracking_uri: str | None = None,
    model_name: str = DEFAULT_MODEL_NAME,
    alias: str | None = "champion",
    version: str | None = None,
    top_k: int | None = None,
) -> pd.DataFrame:
    """Load a registered sklearn pipeline from MLflow and rank accounts by risk score."""
    repo_root = Path(__file__).resolve().parents[1]
    configure_mlflow(tracking_uri=tracking_uri, base_dir=repo_root)

    if version is not None:
        model_uri = f"models:/{model_name}/{version}"
    elif alias is not None:
        model_uri = f"models:/{model_name}@{alias}"
    else:
        raise ValueError("Specify either 'alias' or 'version'.")

    model = mlflow.sklearn.load_model(model_uri)
    _, X, y = build_account_features(data_dir or DEFAULT_DATA_DIR)
    scores = model.predict_proba(X)[:, 1]

    ranked = (
        pd.DataFrame(
            {
                "acct_id": X.index,
                "risk_score": scores,
                "prior_sar_count": y.to_numpy(),
                "degree": X["degree"].astype(int).to_numpy(),
                "out_sum": X["out_sum"].to_numpy(),
                "in_sum": X["in_sum"].to_numpy(),
            }
        )
        .sort_values("risk_score", ascending=False)
        .reset_index(drop=True)
    )
    if top_k is not None:
        return ranked.head(top_k)
    return ranked


def main() -> None:
    parser = argparse.ArgumentParser(description="Score accounts using an MLflow registered model.")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--tracking-uri", type=str, default=None)
    parser.add_argument("--model-name", type=str, default=DEFAULT_MODEL_NAME)
    parser.add_argument("--alias", type=str, default="champion")
    parser.add_argument("--version", type=str, default=None)
    parser.add_argument("--top-k", type=int, default=15)
    args = parser.parse_args()

    ranked = score_accounts(
        data_dir=args.data_dir,
        tracking_uri=args.tracking_uri,
        model_name=args.model_name,
        alias=None if args.version is not None else args.alias,
        version=args.version,
        top_k=args.top_k,
    )
    print(ranked.to_string(index=False))


if __name__ == "__main__":
    main()

