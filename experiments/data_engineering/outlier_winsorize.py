"""Quantile clipping and Tukey IQR winsorization for numeric outlier control."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-021",
    "title": "Quantile & IQR Outlier Winsorizer",
    "category": "data_engineering",
    "problem_statement": (
        "Cap extreme numeric values using quantile tails or Tukey IQR fences so outliers "
        "do not skew downstream means, scalers, or linear models while keeping row count fixed."
    ),
    "explanation": (
        "Computes lower and upper bounds either from empirical percentiles [p_low, p_high] "
        "or from [Q1 - k*IQR, Q3 + k*IQR], then clips values into the closed interval and "
        "reports how many points were capped on each tail."
    ),
    "time_complexity": "O(n) expected selection for quantiles and clipping",
    "space_complexity": "O(n) clipped array copy",
    "applications": [
        "Latency and revenue feature stabilization",
        "Pre-regression robust scaling",
        "Telemetry spike capping before dashboard aggregation",
    ],
    "limitations": [
        "Winsorization masks genuine rare fraud or outage events unless flags are retained.",
        "Symmetric quantile clipping can trim valid heavy tails on skewed distributions.",
    ],
    "example_input": "200 normal values injected with 4 extreme outliers",
    "example_output": "Clipped array preserving length with sharply reduced variance",
}


def winsorize_quantile(
    values: np.ndarray,
    lower_q: float = 0.05,
    upper_q: float = 0.95,
) -> tuple[np.ndarray, dict[str, float | int]]:
    arr = np.asarray(values, dtype=float)
    lo = float(np.quantile(arr, lower_q))
    hi = float(np.quantile(arr, upper_q))
    clipped = np.clip(arr, lo, hi)
    return clipped, {
        "lower_bound": round(lo, 4),
        "upper_bound": round(hi, 4),
        "low_clipped": int(np.sum(arr < lo)),
        "high_clipped": int(np.sum(arr > hi)),
    }


def winsorize_iqr(
    values: np.ndarray,
    factor: float = 1.5,
) -> tuple[np.ndarray, dict[str, float | int]]:
    arr = np.asarray(values, dtype=float)
    q1, q3 = np.quantile(arr, [0.25, 0.75])
    iqr = float(q3 - q1)
    lo = float(q1 - factor * iqr)
    hi = float(q3 + factor * iqr)
    clipped = np.clip(arr, lo, hi)
    return clipped, {
        "lower_bound": round(lo, 4),
        "upper_bound": round(hi, 4),
        "low_clipped": int(np.sum(arr < lo)),
        "high_clipped": int(np.sum(arr > hi)),
    }


def run_experiment() -> dict:
    rng = np.random.default_rng(13)
    data = rng.normal(50.0, 5.0, size=200)
    data[[0, 1]] = [-100.0, -80.0]
    data[[2, 3]] = [250.0, 300.0]
    q_clip, q_stats = winsorize_quantile(data, 0.05, 0.95)
    i_clip, i_stats = winsorize_iqr(data, factor=1.5)
    return build_result(
        task_id="DE-021",
        title=str(EXPERIMENT_META["title"]),
        parameters={"samples": len(data), "lower_q": 0.05, "upper_q": 0.95, "iqr_factor": 1.5},
        metrics={
            "raw_std": round(float(np.std(data)), 4),
            "quantile_std": round(float(np.std(q_clip)), 4),
            "iqr_std": round(float(np.std(i_clip)), 4),
            "quantile_clipped_total": int(q_stats["low_clipped"]) + int(q_stats["high_clipped"]),
            "iqr_clipped_total": int(i_stats["low_clipped"]) + int(i_stats["high_clipped"]),
        },
        observations=[
            "Both methods preserved all 200 rows while shrinking outlier-inflated standard deviation.",
            "IQR fences specifically isolated the 4 injected extremes with minimal distortion to core points.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
