"""Tests for feature engineering, MLflow experiment tracking, and model versioning."""
import mlflow
from mlflow import MlflowClient

from ml.features import FEATURE_COLS, build_account_features
from ml.score import score_accounts
from ml.train import DEFAULT_EXPERIMENT, DEFAULT_MODEL_NAME, train_and_track


def test_account_features_shape_and_no_leakage():
    features, X, y = build_account_features()
    assert X.shape == (1446, len(FEATURE_COLS))
    assert int(y.sum()) == 73
    assert "label" not in X.columns
    assert "prior_sar_count" not in X.columns
    assert not X.isna().any().any()
    assert len(features) == 1446


def test_mlflow_training_logs_runs_and_registers_versions(tmp_path):
    db_path = (tmp_path / "mlflow.db").resolve()
    tracking_uri = f"sqlite:///{db_path.as_posix()}"

    summary = train_and_track(
        tracking_uri=tracking_uri,
        experiment_name=DEFAULT_EXPERIMENT,
        registered_model_name=DEFAULT_MODEL_NAME,
        register_models=True,
        base_dir=tmp_path,
    )

    assert len(summary) == 2
    assert set(summary["candidate"]) == {"random_forest", "logistic_regression"}
    assert summary.loc[0, "candidate"] == "random_forest"
    assert summary.loc[0, "cv_roc_auc_mean"] > 0.80
    assert summary.loc[0, "alias"] == "champion"

    client = MlflowClient(tracking_uri=tracking_uri)
    versions = client.search_model_versions(f"name='{DEFAULT_MODEL_NAME}'")
    assert len(versions) == 2

    champion = client.get_model_version_by_alias(DEFAULT_MODEL_NAME, "champion")
    assert str(champion.version) == str(summary.loc[0, "model_version"])

    mlflow.set_tracking_uri(tracking_uri)
    scored = score_accounts(
        tracking_uri=tracking_uri,
        model_name=DEFAULT_MODEL_NAME,
        alias="champion",
        top_k=10,
    )
    assert len(scored) == 10
    assert scored["risk_score"].between(0.0, 1.0).all()
    assert scored["risk_score"].is_monotonic_decreasing

