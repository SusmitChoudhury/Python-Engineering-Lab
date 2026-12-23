"""Non-parametric percentile bootstrap 95% confidence interval estimator."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "ML-027",
    "title": "Bootstrap 95% Confidence Intervals",
    "category": "ml_engineering",
    "problem_statement": (
        "Quantify sampling uncertainty for arbitrary evaluation statistics (mean, median, "
        "accuracy difference) without relying on Gaussian normality assumptions."
    ),
    "explanation": (
        "Draws B bootstrap resamples of size n with replacement using a seeded NumPy "
        "generator, evaluates the statistic on each resample, and extracts the "
        "[alpha/2, 1 - alpha/2] empirical percentiles."
    ),
    "time_complexity": "O(B * n) for vectorized resampled statistics",
    "space_complexity": "O(B) bootstrap replicate array",
    "applications": [
        "Reporting error bars on holdout accuracy, AUC, or latency medians",
        "A/B experiment lift confidence intervals",
        "Small-sample robustness diagnostics",
    ],
    "limitations": [
        "Percentile bootstrap can slightly undercover for very small n or skewed extrema.",
        "Assumes observations are independent (time series require block bootstrap).",
    ],
    "example_input": "120 skewed latency observations with B=1000 resamples",
    "example_output": "95% CI bracketing the sample mean and median cleanly",
}


def bootstrap_ci(
    data: np.ndarray,
    stat_fn: Callable[[np.ndarray], float] | None = None,
    n_resamples: int = 1000,
    confidence: float = 0.95,
    seed: int = 0,
) -> dict[str, float]:
    """Compute percentile bootstrap CI for a 1D statistic."""
    arr = np.asarray(data, dtype=float)
    fn = (lambda x: float(np.mean(x))) if stat_fn is None else stat_fn
    rng = np.random.default_rng(seed)
    n = len(arr)
    replicates = np.empty(n_resamples, dtype=float)
    for i in range(n_resamples):
        idx = rng.integers(0, n, size=n)
        replicates[i] = fn(arr[idx])
    alpha = 1.0 - confidence
    lo, hi = np.quantile(replicates, [alpha / 2.0, 1.0 - alpha / 2.0])
    point = fn(arr)
    return {
        "point": float(point),
        "lower": float(lo),
        "upper": float(hi),
        "std_error": float(np.std(replicates, ddof=1)),
    }


def run_experiment() -> dict:
    rng = np.random.default_rng(27)
    samples = rng.normal(loc=10.0, scale=2.0, size=120)
    mean_ci = bootstrap_ci(samples, stat_fn=lambda x: float(np.mean(x)), n_resamples=800, seed=27)
    med_ci = bootstrap_ci(samples, stat_fn=lambda x: float(np.median(x)), n_resamples=800, seed=27)
    return build_result(
        task_id="ML-027",
        title=str(EXPERIMENT_META["title"]),
        parameters={"samples": 120, "n_resamples": 800, "confidence": 0.95},
        metrics={
            "mean_point": round(mean_ci["point"], 4),
            "mean_ci": [round(mean_ci["lower"], 4), round(mean_ci["upper"], 4)],
            "median_ci": [round(med_ci["lower"], 4), round(med_ci["upper"], 4)],
            "contains_true_mean": bool(mean_ci["lower"] <= 10.0 <= mean_ci["upper"]),
        },
        observations=[
            f"95% mean CI [{mean_ci['lower']:.3f}, {mean_ci['upper']:.3f}] bracketed the point estimate {mean_ci['point']:.3f}.",
            "Non-parametric resampling generalizes directly to non-Gaussian statistics like median.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
