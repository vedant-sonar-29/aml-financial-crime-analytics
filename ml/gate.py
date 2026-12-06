"""Quality gate for the MLflow champion model, used by the CI/CD pipeline.

`python -m ml.train --output-json mlflow-summary.json` writes one record per candidate
model. This module reads that file, looks at the champion (the model the registry
would serve) and exits non-zero if any metric is below its threshold. A pipeline that
only checks "did training run?" would happily ship a worse model; this makes a
regression in model quality fail the build just like a failing unit test.

Thresholds default to values a little below the current baseline
(random forest: ROC-AUC 0.865, PR-AUC 0.429, top-20% coverage 0.740) so ordinary
library-version noise does not fail the build but a real regression does.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DEFAULT_THRESHOLDS: dict[str, float] = {
    "cv_roc_auc_mean": 0.80,
    "cv_pr_auc_mean": 0.35,
    "top20pct_coverage": 0.65,
}

METRIC_LABELS = {
    "cv_roc_auc_mean": "ROC-AUC (5-fold CV mean)",
    "cv_pr_auc_mean": "PR-AUC (5-fold CV mean)",
    "top20pct_coverage": "Suspicious accounts found in top 20% of queue",
}


@dataclass(frozen=True)
class GateCheck:
    metric: str
    value: float | None
    threshold: float

    @property
    def passed(self) -> bool:
        return self.value is not None and self.value >= self.threshold


def pick_champion(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Return the record tagged ``champion``, else the one with the best ROC-AUC."""
    if not records:
        raise ValueError("The training summary contains no models.")
    for record in records:
        if record.get("alias") == "champion":
            return record
    return max(records, key=lambda r: r.get("cv_roc_auc_mean", float("-inf")))


def evaluate_gate(
    records: list[dict[str, Any]], thresholds: dict[str, float] | None = None
) -> tuple[dict[str, Any], list[GateCheck]]:
    """Check the champion against every threshold. Returns (champion, checks)."""
    thresholds = thresholds or DEFAULT_THRESHOLDS
    champion = pick_champion(records)
    checks = [
        GateCheck(metric, champion.get(metric), minimum)
        for metric, minimum in thresholds.items()
    ]
    return champion, checks


def render_markdown(champion: dict[str, Any], checks: list[GateCheck]) -> str:
    verdict = "PASSED" if all(c.passed for c in checks) else "FAILED"
    lines = [
        f"### Model quality gate: {verdict}",
        "",
        f"Champion: `{champion.get('candidate', 'unknown')}` "
        f"(registry version {champion.get('model_version', 'n/a')})",
        "",
        "| Metric | Value | Minimum | Result |",
        "|---|---|---|---|",
    ]
    for check in checks:
        value = "missing" if check.value is None else f"{check.value:.3f}"
        result = "pass" if check.passed else "FAIL"
        label = METRIC_LABELS.get(check.metric, check.metric)
        lines.append(f"| {label} | {value} | {check.threshold:.2f} | {result} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fail if the champion model is below threshold.")
    parser.add_argument("--summary", type=Path, default=Path("mlflow-summary.json"))
    parser.add_argument("--min-roc-auc", type=float, default=DEFAULT_THRESHOLDS["cv_roc_auc_mean"])
    parser.add_argument("--min-pr-auc", type=float, default=DEFAULT_THRESHOLDS["cv_pr_auc_mean"])
    parser.add_argument(
        "--min-top20-coverage", type=float, default=DEFAULT_THRESHOLDS["top20pct_coverage"]
    )
    args = parser.parse_args(argv)

    records = json.loads(args.summary.read_text(encoding="utf-8"))
    champion, checks = evaluate_gate(
        records,
        {
            "cv_roc_auc_mean": args.min_roc_auc,
            "cv_pr_auc_mean": args.min_pr_auc,
            "top20pct_coverage": args.min_top20_coverage,
        },
    )
    report = render_markdown(champion, checks)
    print(report)

    # On GitHub Actions this appears on the run's summary page.
    summary_file = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_file:
        with open(summary_file, "a", encoding="utf-8") as handle:
            handle.write(report)

    return 0 if all(c.passed for c in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
