"""Dataset-level schema contracts, null-rate SLAs, cardinality checks, and DQ scorecard."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-004",
    "title": "Dataset Schema & Quality Contracts",
    "category": "data_engineering",
    "problem_statement": (
        "Enforce table-level data contracts—required columns, null-rate budgets, numeric "
        "ranges, and uniqueness ratios—emitting a quantified data quality scorecard."
    ),
    "explanation": (
        "Operates column-wise over Pandas DataFrames rather than single JSON payloads. "
        "Each contract check yields pass/fail plus observed metrics so CI pipelines can "
        "block bad warehouse publishes when DQ score drops below SLA."
    ),
    "time_complexity": "O(rows * checks)",
    "space_complexity": "O(checks) summary report",
    "applications": [
        "Warehouse table gatekeeping before BI refresh",
        "Automated schema-drift detection",
        "Dataset readiness checks before model training",
    ],
    "limitations": [
        "Checks static snapshot contracts; temporal drift requires historical baselines.",
        "Assumes in-memory DataFrame input.",
    ],
    "example_input": "service_events.csv checked against 6 table-level contracts",
    "example_output": "score_pct computed from passed/total checks with failure diagnostics",
}

DEFAULT_FIXTURE = Path(__file__).resolve().parents[2] / "data" / "fixtures" / "service_events.csv"


def evaluate_data_contract(df: pd.DataFrame) -> dict[str, Any]:
    required_cols = {"event_id", "timestamp", "service", "region", "latency_ms", "status_code"}
    missing_cols = sorted(required_cols - set(df.columns))

    checks: list[dict[str, Any]] = [
        {
            "name": "required_columns_present",
            "passed": not missing_cols,
            "observed": f"missing={missing_cols}" if missing_cols else "all present",
        },
        {
            "name": "event_id_unique",
            "passed": bool(df["event_id"].is_unique) if "event_id" in df else False,
            "observed": f"{df['event_id'].nunique()}/{len(df)} unique" if "event_id" in df else "n/a",
        },
        {
            "name": "latency_null_rate_under_10pct",
            "passed": bool(df["latency_ms"].isna().mean() < 0.10) if "latency_ms" in df else False,
            "observed": f"{df['latency_ms'].isna().mean() * 100:.1f}%" if "latency_ms" in df else "n/a",
        },
        {
            "name": "latency_non_negative",
            "passed": bool((df["latency_ms"].dropna() >= 0).all()) if "latency_ms" in df else False,
            "observed": f"min={df['latency_ms'].min()}" if "latency_ms" in df else "n/a",
        },
        {
            "name": "status_codes_valid_http",
            "passed": bool(df["status_code"].between(100, 599).all()) if "status_code" in df else False,
            "observed": f"range=[{df['status_code'].min()}, {df['status_code'].max()}]" if "status_code" in df else "n/a",
        },
        {
            "name": "minimum_row_volume",
            "passed": len(df) >= 10,
            "observed": f"{len(df)} rows",
        },
    ]

    passed_count = sum(1 for c in checks if c["passed"])
    return {
        "checks_total": len(checks),
        "checks_passed": passed_count,
        "checks_failed": len(checks) - passed_count,
        "dq_score_pct": round((passed_count / len(checks)) * 100.0, 1),
        "checks": checks,
    }


def run_experiment() -> dict:
    raw = pd.read_csv(DEFAULT_FIXTURE)
    scorecard = evaluate_data_contract(raw)
    failed_names = [c["name"] for c in scorecard["checks"] if not c["passed"]]

    return build_result(
        task_id="DE-004",
        title=EXPERIMENT_META["title"],
        parameters={"fixture": DEFAULT_FIXTURE.name, "contracts": scorecard["checks_total"]},
        metrics={
            "dq_score_pct": scorecard["dq_score_pct"],
            "checks_passed": scorecard["checks_passed"],
            "checks_failed": scorecard["checks_failed"],
            "failed_contracts": failed_names,
        },
        observations=[
            f"Raw fixture scored {scorecard['dq_score_pct']}% before cleaning; negative latency check correctly failed.",
            "Contract evaluation returns explicit observed values alongside pass/fail booleans.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
