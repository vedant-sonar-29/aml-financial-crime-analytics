"""Smoke tests for the Streamlit dashboard, run headlessly with Streamlit's AppTest."""
import shutil
from pathlib import Path

import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
DASHBOARD = ROOT / "AMLSim-master" / "dashboard.py"
SAMPLE = ROOT / "AMLSim-master" / "outputs" / "sample"


@pytest.fixture(autouse=True)
def fresh_cache():
    # The dashboard caches CSV loads; clear so each test sees its own data directory.
    st.cache_data.clear()
    yield
    st.cache_data.clear()


def test_dashboard_renders_without_errors():
    app = AppTest.from_file(str(DASHBOARD), default_timeout=120).run()
    assert not app.exception
    assert not app.error
    assert len(app.metric) >= 4


def test_headline_kpis_match_the_sample_data():
    app = AppTest.from_file(str(DASHBOARD), default_timeout=120).run()
    kpis = {m.label: m.value for m in app.metric}

    n_tx = len(pd.read_csv(SAMPLE / "transactions.csv"))
    n_accounts = len(pd.read_csv(SAMPLE / "accounts.csv"))
    assert any(f"{n_tx:,}" == v for label, v in kpis.items() if "Total Transactions" in label)
    assert any(f"{n_accounts:,}" == v for label, v in kpis.items() if "Total Accounts" in label)


def test_dashboard_stops_with_a_clear_error_when_data_is_missing(tmp_path):
    # Copy only the script: no outputs/sample next to it.
    lonely = tmp_path / "dashboard.py"
    shutil.copy(DASHBOARD, lonely)
    app = AppTest.from_file(str(lonely), default_timeout=60).run()
    assert [e.value for e in app.error if "missing or empty" in e.value]
    assert len(app.metric) == 0
