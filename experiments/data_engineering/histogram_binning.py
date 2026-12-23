"""Equi-width and equi-depth (quantile) histogram binning utility."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-030",
    "title": "Equi-Width & Quantile Binning",
    "category": "data_engineering",
    "problem_statement": (
        "Discretize continuous numeric columns into equi-width or balanced equi-depth "
        "(quantile) buckets for feature engineering, reporting histograms, and sketch summaries."
    ),
    "explanation": (
        "Equi-width partitions [min, max] into equal linear intervals while quantile binning "
        "places cutpoints at empirical percentiles so skewed distributions yield balanced "
        "bin counts. Duplicate quantile edges are collapsed cleanly."
    ),
    "time_complexity": "O(n log b) binning with np.digitize / np.histogram",
    "space_complexity": "O(n + b) bin assignments and edge vectors",
    "applications": [
        "Latency histogram dashboards and bucketed reporting",
        "Continuous feature discretization for scorecards",
        "Data skew inspection on heavy-tailed metrics",
    ],
    "limitations": [
        "Equi-width leaves mostly empty bins on strongly right-skewed data.",
        "Tied values can collapse quantile bin counts below the requested k.",
    ],
    "example_input": "400 log-normal latency samples discretized into 5 bins",
    "example_output": "Skewed equi-width counts vs balanced quantile counts",
}


def equi_width_bin(values: np.ndarray, num_bins: int = 5) -> tuple[np.ndarray, np.ndarray]:
    arr = np.asarray(values, dtype=float)
    lo, hi = float(arr.min()), float(arr.max())
    edges = np.linspace(lo, hi, num_bins + 1)
    if lo == hi:
        return np.zeros(len(arr), dtype=int), edges
    counts, edges = np.histogram(arr, bins=edges)
    return counts.astype(int), np.asarray(edges, dtype=float)


def quantile_bin(values: np.ndarray, num_bins: int = 5) -> tuple[np.ndarray, np.ndarray]:
    arr = np.asarray(values, dtype=float)
    edges = np.unique(np.quantile(arr, np.linspace(0.0, 1.0, num_bins + 1)))
    if len(edges) < 2:
        return np.array([len(arr)], dtype=int), edges
    counts, edges = np.histogram(arr, bins=edges)
    return counts.astype(int), np.asarray(edges, dtype=float)


def run_experiment() -> dict:
    rng = np.random.default_rng(19)
    latencies = rng.lognormal(mean=3.2, sigma=0.9, size=400)
    ew_counts, _ = equi_width_bin(latencies, num_bins=5)
    qt_counts, _ = quantile_bin(latencies, num_bins=5)
    ew_spread = int(ew_counts.max() - ew_counts.min())
    qt_spread = int(qt_counts.max() - qt_counts.min())
    return build_result(
        task_id="DE-030",
        title=str(EXPERIMENT_META["title"]),
        parameters={"samples": len(latencies), "num_bins": 5, "seed": 19},
        metrics={
            "equi_width_counts": ew_counts.tolist(),
            "quantile_counts": qt_counts.tolist(),
            "equi_width_spread": ew_spread,
            "quantile_spread": qt_spread,
            "counts_conserved": bool(int(ew_counts.sum()) == int(qt_counts.sum()) == len(latencies)),
        },
        observations=[
            f"Quantile binning cut count spread from {ew_spread} (equi-width) down to {qt_spread}.",
            "Both binning modes conserved all 400 log-normal observations exactly.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
