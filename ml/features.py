"""Account-level feature engineering for AMLSim risk ranking models."""
from pathlib import Path

import numpy as np
import pandas as pd

DEFAULT_DATA_DIR = Path(__file__).resolve().parents[1] / "AMLSim-master" / "outputs" / "sample"

FEATURE_COLS = [
    "out_cnt",
    "in_cnt",
    "out_nuniq",
    "in_nuniq",
    "degree",
    "out_sum",
    "in_sum",
    "out_mean",
    "out_std",
    "in_mean",
    "net_flow",
    "flow_ratio",
    "initial_deposit",
]


def build_account_features(data_dir: Path | str | None = None) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series]:
    """Build the 13 behavioral and balance features per account from AMLSim CSVs.

    Returns (features_df, X, y) indexed by ``acct_id``. Target-derived columns
    and alert/SAR identifiers are excluded from ``X``.
    """
    sample_dir = Path(data_dir) if data_dir is not None else DEFAULT_DATA_DIR
    accounts = pd.read_csv(sample_dir / "accounts.csv")
    tx = pd.read_csv(sample_dir / "transactions.csv", parse_dates=["tran_timestamp"])

    accounts.columns = accounts.columns.astype(str).str.strip()
    tx.columns = tx.columns.astype(str).str.strip()
    accounts["prior_sar_count"] = accounts["prior_sar_count"].astype(bool)
    tx["is_sar"] = tx["is_sar"].astype(bool)

    sent = tx.groupby("orig_acct").agg(
        out_cnt=("tran_id", "count"),
        out_nuniq=("bene_acct", "nunique"),
        out_sum=("base_amt", "sum"),
        out_mean=("base_amt", "mean"),
        out_std=("base_amt", "std"),
    )
    sent.index.name = "acct_id"

    received = tx.groupby("bene_acct").agg(
        in_cnt=("tran_id", "count"),
        in_nuniq=("orig_acct", "nunique"),
        in_sum=("base_amt", "sum"),
        in_mean=("base_amt", "mean"),
    )
    received.index.name = "acct_id"

    features = (
        accounts[["acct_id", "initial_deposit", "prior_sar_count"]]
        .set_index("acct_id")
        .join(sent)
        .join(received)
        .fillna(0)
    )
    features["degree"] = features["out_nuniq"] + features["in_nuniq"]
    features["net_flow"] = features["in_sum"] - features["out_sum"]
    features["flow_ratio"] = (
        (features["in_sum"] / features["out_sum"].replace(0, np.nan))
        .replace([np.inf, -np.inf], np.nan)
        .fillna(0)
    )
    features["label"] = features["prior_sar_count"].astype(int)

    X = features[FEATURE_COLS].replace([np.inf, -np.inf], np.nan).astype(float)
    y = features["label"].astype(int)
    return features, X, y

