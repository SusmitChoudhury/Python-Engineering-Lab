"""Declarative SLA data quality gate runner."""

from __future__ import annotations

from typing import Any

import pandas as pd

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-025",
    "title": "Declarative Quality Gate Runner",
    "category": "data_engineering",
    "problem_statement": (
        "Evaluate declarative SLA thresholds (freshness, null rate, uniqueness, row count "
        "floor, numeric range) and produce a deterministic pass/warn/fail gate verdict."
    ),
    "explanation": (
        "Compiles each rule dict into an executable metric probe, compares observed values "
        "against configured bounds, classifies failures by severity ('error' vs 'warn'), "
        "and computes an overall release gate decision."
    ),
    "time_complexity": "O(R * n) for R rules evaluated over n rows",
    "space_complexity": "O(R) rule report results",
    "applications": [
        "CI/CD pre-publish checks for analytical marts",
        "Airflow/Dagster circuit-breaker data gates",
        "Automated SLA compliance reporting",
    ],
    "limitations": [
        "In-memory rule evaluation scans the DataFrame once per check.",
        "Thresholds are static rather than seasonal anomaly bounds.",
    ],
    "example_input": "5 declarative rules evaluated against a 6-row orders table",
    "example_output": "Per-rule verdicts and composite gate status (PASS/FAIL)",
}


def _evaluate_rule(df: pd.DataFrame, rule: dict[str, Any]) -> tuple[float, bool]:
    kind = rule["kind"]
    if kind == "min_rows":
        val = float(len(df))
        return val, val >= int(rule["threshold"])
    if kind == "max_null_rate":
        rate = 0.0 if len(df) == 0 else float(df[rule["column"]].isna().mean())
        return rate, rate <= float(rule["threshold"])
    if kind == "unique_key":
        dups = float(df.duplicated(subset=[rule["column"]]).sum())
        return dups, dups == 0.0
    if kind == "min_value":
        low = float(df[rule["column"]].min())
        return low, low >= float(rule["threshold"])
    if kind == "max_p95":
        p95 = float(df[rule["column"]].quantile(0.95))
        return p95, p95 <= float(rule["threshold"])
    raise ValueError(f"Unsupported quality rule kind: {kind}")


def run_quality_gates(
    df: pd.DataFrame,
    rules: list[dict[str, Any]],
) -> dict[str, Any]:
    """Run declarative quality rules and return itemized outcomes and gate verdict."""
    results: list[dict[str, Any]] = []
    errors = 0
    warnings = 0
    for rule in rules:
        observed, passed = _evaluate_rule(df, rule)
        severity = rule.get("severity", "error")
        if not passed:
            if severity == "warn":
                warnings += 1
            else:
                errors += 1
        results.append(
            {
                "name": rule["name"],
                "kind": rule["kind"],
                "observed": round(observed, 4),
                "passed": passed,
                "severity": severity,
            }
        )
    return {
        "gate_passed": errors == 0,
        "rules_total": len(rules),
        "rules_passed": sum(1 for item in results if item["passed"]),
        "errors": errors,
        "warnings": warnings,
        "results": results,
    }


def run_experiment() -> dict:
    df = pd.DataFrame(
        {
            "order_id": [1, 2, 3, 4, 5, 6],
            "amount": [10.0, 25.0, 40.0, 55.0, 70.0, 95.0],
            "latency_ms": [20.0, 35.0, 40.0, 50.0, 120.0, 260.0],
            "region": ["us", "eu", "us", "ap", None, "eu"],
        }
    )
    rules = [
        {"name": "min_volume", "kind": "min_rows", "threshold": 5, "severity": "error"},
        {"name": "order_pk_unique", "kind": "unique_key", "column": "order_id", "severity": "error"},
        {"name": "non_negative_amount", "kind": "min_value", "column": "amount", "threshold": 0.0, "severity": "error"},
        {"name": "region_null_sla", "kind": "max_null_rate", "column": "region", "threshold": 0.25, "severity": "error"},
        {"name": "latency_p95_warn", "kind": "max_p95", "column": "latency_ms", "threshold": 200.0, "severity": "warn"},
    ]
    report = run_quality_gates(df, rules)
    return build_result(
        task_id="DE-025",
        title=str(EXPERIMENT_META["title"]),
        parameters={"rows": len(df), "rule_count": len(rules)},
        metrics={
            "gate_passed": report["gate_passed"],
            "rules_passed": report["rules_passed"],
            "errors": report["errors"],
            "warnings": report["warnings"],
        },
        observations=[
            "Gate passed with 0 blocking errors while surfacing 1 latency p95 SLA warning.",
            "Severity separation prevents noisy warnings from halting critical ETL publishes.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
