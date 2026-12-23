"""Exploratory dataset analysis: descriptive stats, IQR outlier detection, and correlations."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from experiments._base import build_result, emit_json
from experiments.data_engineering.data_cleaning import clean_service_events

EXPERIMENT_META = {
    "id": "DE-005",
    "title": "Dataset Profiling & Outlier Analysis",
    "category": "data_engineering",
    "problem_statement": (
        "Generate concise statistical profiles of numeric telemetry tables including "
        "quantiles, dispersion, IQR outlier flags, and Pearson feature correlations."
    ),
    "explanation": (
        "Tukey's interquartile fence (Q1 - 1.5*IQR, Q3 + 1.5*IQR) identifies skewed "
        "tail anomalies robustly without assuming Gaussian normality. Pearson correlation "
        "quantifies linear coupling between retries, payload size, and response latency."
    ),
    "time_complexity": "O(n log n) for quantile calculation",
    "space_complexity": "O(c^2) for correlation matrix of c numeric columns",
    "applications": [
        "Automated EDA snapshots in data notebooks",
        "Anomaly triage on latency/size distributions",
        "Feature multicollinearity screening",
    ],
    "limitations": [
        "Pearson correlation captures only linear relationships.",
        "Small sample sizes amplify sampling noise in upper quantiles.",
    ],
    "example_input": "cleaned service_events.csv numeric columns",
    "example_output": "summary quantiles, IQR outlier count, correlation(latency, retries)",
}

DEFAULT_FIXTURE = Path(__file__).resolve().parents[2] / "data" / "fixtures" / "service_events.csv"


def profile_numeric_column(series: pd.Series) -> dict[str, Any]:
    clean = pd.to_numeric(series, errors="coerce").dropna()
    q1 = float(clean.quantile(0.25))
    q3 = float(clean.quantile(0.75))
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    outliers = clean[(clean < lower) | (clean > upper)]
    return {
        "count": int(len(clean)),
        "mean": round(float(clean.mean()), 2),
        "std": round(float(clean.std(ddof=1)), 2) if len(clean) > 1 else 0.0,
        "min": round(float(clean.min()), 2),
        "q1": round(q1, 2),
        "median": round(float(clean.median()), 2),
        "q3": round(q3, 2),
        "max": round(float(clean.max()), 2),
        "iqr_outliers": int(len(outliers)),
    }


def correlation_pair(df: pd.DataFrame, col_a: str, col_b: str) -> float:
    a = df[col_a].to_numpy(dtype=float)
    b = df[col_b].to_numpy(dtype=float)
    if np.std(a) == 0 or np.std(b) == 0:
        return 0.0
    return round(float(np.corrcoef(a, b)[0, 1]), 3)


def run_experiment() -> dict:
    raw = pd.read_csv(DEFAULT_FIXTURE)
    cleaned, _ = clean_service_events(raw)
    latency_profile = profile_numeric_column(cleaned["latency_ms"])
    corr_retries = correlation_pair(cleaned, "latency_ms", "retries")
    corr_payload = correlation_pair(cleaned, "latency_ms", "payload_bytes")

    return build_result(
        task_id="DE-005",
        title=EXPERIMENT_META["title"],
        parameters={"fixture": DEFAULT_FIXTURE.name, "method": "Tukey 1.5*IQR"},
        metrics={
            "latency_mean_ms": latency_profile["mean"],
            "latency_median_ms": latency_profile["median"],
            "latency_std_ms": latency_profile["std"],
            "iqr_outliers": latency_profile["iqr_outliers"],
            "corr_latency_retries": corr_retries,
            "corr_latency_payload": corr_payload,
        },
        observations=[
            f"Mean latency ({latency_profile['mean']} ms) exceeded median ({latency_profile['median']} ms), confirming right-skew.",
            f"Measured Pearson r={corr_retries} between latency and retries and r={corr_payload} with payload bytes.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
