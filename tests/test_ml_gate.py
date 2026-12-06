"""Tests for the CI model-quality gate."""
import json

import pytest

from ml.gate import DEFAULT_THRESHOLDS, evaluate_gate, main, pick_champion, render_markdown

GOOD = {
    "candidate": "random_forest",
    "model_version": "2",
    "alias": "champion",
    "cv_roc_auc_mean": 0.86,
    "cv_pr_auc_mean": 0.43,
    "top20pct_coverage": 0.74,
}
WEAK = {
    "candidate": "logistic_regression",
    "model_version": "1",
    "alias": "candidate",
    "cv_roc_auc_mean": 0.55,
    "cv_pr_auc_mean": 0.10,
    "top20pct_coverage": 0.20,
}


def write_summary(tmp_path, records):
    path = tmp_path / "summary.json"
    path.write_text(json.dumps(records), encoding="utf-8")
    return path


def test_gate_passes_for_a_healthy_champion():
    _, checks = evaluate_gate([GOOD, WEAK])
    assert all(c.passed for c in checks)


def test_gate_only_judges_the_champion_not_every_candidate():
    # The weak candidate is below every threshold, but it is not what gets served.
    champion, _ = evaluate_gate([WEAK, GOOD])
    assert champion["candidate"] == "random_forest"


def test_gate_fails_when_a_metric_regresses():
    regressed = {**GOOD, "cv_roc_auc_mean": 0.70}
    _, checks = evaluate_gate([regressed])
    failed = [c.metric for c in checks if not c.passed]
    assert failed == ["cv_roc_auc_mean"]


def test_gate_fails_when_a_metric_is_missing():
    incomplete = {k: v for k, v in GOOD.items() if k != "cv_pr_auc_mean"}
    _, checks = evaluate_gate([incomplete])
    assert any(c.metric == "cv_pr_auc_mean" and not c.passed for c in checks)


def test_champion_falls_back_to_best_roc_auc_without_alias():
    a = {**GOOD, "alias": None, "cv_roc_auc_mean": 0.81}
    b = {**GOOD, "alias": None, "cv_roc_auc_mean": 0.90, "candidate": "other"}
    assert pick_champion([a, b])["candidate"] == "other"


def test_empty_summary_is_an_error():
    with pytest.raises(ValueError):
        pick_champion([])


def test_report_is_markdown_with_verdict():
    champion, checks = evaluate_gate([GOOD])
    report = render_markdown(champion, checks)
    assert "PASSED" in report and "| Metric |" in report


def test_main_exit_codes_and_github_summary(tmp_path, monkeypatch):
    step_summary = tmp_path / "step_summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(step_summary))

    assert main(["--summary", str(write_summary(tmp_path, [GOOD, WEAK]))]) == 0
    assert "PASSED" in step_summary.read_text(encoding="utf-8")

    bad = write_summary(tmp_path, [{**GOOD, "top20pct_coverage": 0.10}])
    assert main(["--summary", str(bad)]) == 1


def test_thresholds_sit_below_the_current_baseline():
    # Guards against someone raising a threshold above what the model achieves.
    assert DEFAULT_THRESHOLDS["cv_roc_auc_mean"] < GOOD["cv_roc_auc_mean"]
