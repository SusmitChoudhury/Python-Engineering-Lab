"""Population Stability Index (PSI) feature distribution drift detector."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-020",
    "title": "Population Stability Index Drift Check",
    "category": "data_engineering",
    "problem_statement": (
        "Quantify distribution shift between a baseline reference feature distribution and "
        "a current production batch using binned Population Stability Index (PSI)."
    ),
    "explanation": (
        "Builds quantile bin edges from the reference distribution with (-inf, +inf) outer "
        "edges, computes smoothed proportions in each bin, and sums "
        "(actual_i - expected_i) * ln(actual_i / expected_i). Standard rules classify "
        "PSI < 0.10 stable, 0.10-0.25 moderate shift, and >= 0.25 major drift."
    ),
    "time_complexity": "O((n + m) log b) for binning n baseline and m current samples into b bins",
    "space_complexity": "O(b) bin edges and histogram counts",
    "applications": [
        "ML feature monitoring in production pipelines",
        "Scorecard drift surveillance in credit risk",
        "Automated retraining trigger alerts",
    ],
    "limitations": [
        "PSI ignores multivariate correlations between features.",
        "Bin count choice and tiny sample sizes affect variance of the statistic.",
    ],
    "example_input": "Baseline N(0,1) vs stable and shifted production samples (n=500)",
    "example_output": "Low PSI (<0.10) for stable batch, high PSI (>0.25) for shifted batch",
}


def compute_psi(
    expected: np.ndarray,
    actual: np.ndarray,
    bins: int = 10,
    eps: float = 1e-6,
) -> float:
    """Compute Population Stability Index using baseline quantile edges."""
    exp_arr = np.asarray(expected, dtype=float)
    act_arr = np.asarray(actual, dtype=float)
    quantiles = np.linspace(0.0, 1.0, bins + 1)
    edges = np.unique(np.quantile(exp_arr, quantiles))
    if len(edges) < 2:
        return 0.0
    edges[0] = -np.inf
    edges[-1] = np.inf
    exp_counts, _ = np.histogram(exp_arr, bins=edges)
    act_counts, _ = np.histogram(act_arr, bins=edges)
    exp_pct = np.clip(exp_counts / len(exp_arr), eps, None)
    act_pct = np.clip(act_counts / len(act_arr), eps, None)
    psi = float(np.sum((act_pct - exp_pct) * np.log(act_pct / exp_pct)))
    return max(0.0, psi)


def classify_psi(psi: float) -> str:
    if psi < 0.10:
        return "stable"
    if psi < 0.25:
        return "moderate_shift"
    return "major_drift"


def run_experiment() -> dict:
    rng = np.random.default_rng(42)
    baseline = rng.normal(0.0, 1.0, size=600)
    stable = rng.normal(0.05, 1.0, size=600)
    shifted = rng.normal(0.9, 1.2, size=600)
    psi_stable = compute_psi(baseline, stable, bins=10)
    psi_shifted = compute_psi(baseline, shifted, bins=10)
    return build_result(
        task_id="DE-020",
        title=str(EXPERIMENT_META["title"]),
        parameters={"sample_size": 600, "bins": 10, "seed": 42},
        metrics={
            "psi_stable": round(psi_stable, 4),
            "status_stable": classify_psi(psi_stable),
            "psi_shifted": round(psi_shifted, 4),
            "status_shifted": classify_psi(psi_shifted),
        },
        observations=[
            f"Stable batch scored PSI={psi_stable:.4f} ({classify_psi(psi_stable)}).",
            f"Shifted batch scored PSI={psi_shifted:.4f} ({classify_psi(psi_shifted)}).",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
