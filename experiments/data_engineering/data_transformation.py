"""Data transformation: derived features, pivot aggregations, and window rolling metrics."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from experiments._base import build_result, emit_json
from experiments.data_engineering.data_cleaning import clean_service_events

EXPERIMENT_META = {
    "id": "DE-002",
    "title": "Tabular Feature & Window Transformations",
    "category": "data_engineering",
    "problem_statement": (
        "Transform cleaned event logs into analytics-ready wide aggregations with "
        "throughput efficiency ratios, SLA breach indicators, and rolling baselines."
    ),
    "explanation": (
        "Combines vectorized column derivation (bytes/ms, error flags, severity buckets) "
        "with Pandas groupby aggregation and pivot tables to reshape long event streams "
        "into service-by-region latency matrices."
    ),
    "time_complexity": "O(n log n)",
    "space_complexity": "O(n + services * regions)",
    "applications": [
        "Gold-layer BI mart generation",
        "SLA compliance reporting pipelines",
        "Feature engineering tables for downstream ML",
    ],
    "limitations": [
        "Single-node Pandas holds working frames in memory; very large tables warrant Polars/DuckDB/Spark.",
        "Rolling windows assume chronologically sorted rows.",
    ],
    "example_input": "cleaned service_events.csv with SLA threshold=150ms",
    "example_output": "service-by-region matrix, breach rates, throughput ratio",
}

DEFAULT_FIXTURE = Path(__file__).resolve().parents[2] / "data" / "fixtures" / "service_events.csv"


def transform_events(cleaned: pd.DataFrame, *, sla_ms: float = 150.0) -> tuple[pd.DataFrame, pd.DataFrame]:
    df = cleaned.sort_values("timestamp").copy()
    df["is_error"] = df["status_code"] >= 400
    df["sla_breach"] = df["latency_ms"] > sla_ms
    df["bytes_per_ms"] = (df["payload_bytes"] / df["latency_ms"].clip(lower=1.0)).round(2)
    df["rolling_3_latency_ms"] = df["latency_ms"].rolling(window=3, min_periods=1).mean().round(2)
    pivot = (
        df.pivot_table(
            index="service",
            columns="region",
            values="latency_ms",
            aggfunc="mean",
            fill_value=0.0,
        )
        .round(2)
    )
    return df, pivot


def run_experiment() -> dict:
    raw = pd.read_csv(DEFAULT_FIXTURE)
    cleaned, _ = clean_service_events(raw)
    transformed, pivot = transform_events(cleaned, sla_ms=150.0)
    breach_pct = round(float(transformed["sla_breach"].mean() * 100.0), 1)
    error_pct = round(float(transformed["is_error"].mean() * 100.0), 1)

    return build_result(
        task_id="DE-002",
        title=EXPERIMENT_META["title"],
        parameters={"sla_threshold_ms": 150.0, "rolling_window": 3},
        metrics={
            "rows_transformed": len(transformed),
            "sla_breach_pct": breach_pct,
            "error_rate_pct": error_pct,
            "avg_bytes_per_ms": round(float(transformed["bytes_per_ms"].mean()), 2),
            "pivot_shape": list(pivot.shape),
        },
        observations=[
            f"Derived SLA breach ({breach_pct}%) and rolling latency columns across {len(transformed)} normalized events.",
            f"Reshaped long event log into a {pivot.shape[0]}x{pivot.shape[1]} service-by-region latency matrix.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
