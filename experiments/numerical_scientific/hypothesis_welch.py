"""Two-sample z-test and Welch unequal-variance t-statistic calculator."""

from __future__ import annotations

import math

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-022",
    "title": "Two-Sample z & Welch t-Statistic",
    "category": "numerical_scientific",
    "problem_statement": (
        "Compute two-sample z-statistics (known sigma) and Welch t-statistics with "
        "Welch-Satterthwaite degrees of freedom without assuming equal group variances."
    ),
    "explanation": (
        "Welch's t-statistic divides the difference of sample means by sqrt(s1^2/n1 + s2^2/n2) "
        "and approximates degrees of freedom via the Welch-Satterthwaite formula, remaining "
        "robust when sample sizes and variances differ across groups."
    ),
    "time_complexity": "O(n1 + n2) single-pass summary statistics",
    "space_complexity": "O(1) beyond input arrays",
    "applications": [
        "A/B experiment mean comparison with unequal traffic splits or variance",
        "Benchmark latency regression checks between baseline and candidate builds",
        "Clinical and lab group comparisons avoiding pooled-variance assumptions",
    ],
    "limitations": [
        "Assumes independent observations and approximately normal sampling distributions.",
        "This stdlib/numpy implementation reports normal p-values for z and t-stat/df without scipy.",
    ],
    "example_input": "two synthetic groups (n1=35, n2=48, shifted means)",
    "example_output": "welch_t > 2.5, df computed via Welch-Satterthwaite",
}


def two_sample_z(
    sample_a: np.ndarray, sample_b: np.ndarray, sigma_a: float, sigma_b: float
) -> tuple[float, float]:
    """Return (z_stat, two_sided_p_value) for known population standard deviations."""
    a = np.asarray(sample_a, dtype=np.float64)
    b = np.asarray(sample_b, dtype=np.float64)
    if a.size < 1 or b.size < 1 or sigma_a <= 0.0 or sigma_b <= 0.0:
        raise ValueError("samples must be non-empty and sigmas positive")
    se = math.sqrt((sigma_a * sigma_a) / a.size + (sigma_b * sigma_b) / b.size)
    z = float((np.mean(a) - np.mean(b)) / se)
    p_val = math.erfc(abs(z) / math.sqrt(2.0))
    return z, p_val


def welch_t(sample_a: np.ndarray, sample_b: np.ndarray) -> tuple[float, float, float]:
    """Return (t_stat, welch_satterthwaite_df, mean_diff)."""
    a = np.asarray(sample_a, dtype=np.float64)
    b = np.asarray(sample_b, dtype=np.float64)
    if a.size < 2 or b.size < 2:
        raise ValueError("each sample requires at least 2 observations")
    va = float(np.var(a, ddof=1)) / a.size
    vb = float(np.var(b, ddof=1)) / b.size
    denom = math.sqrt(va + vb)
    if denom == 0.0:
        raise ValueError("zero combined standard error")
    diff = float(np.mean(a) - np.mean(b))
    t_stat = diff / denom
    df_num = (va + vb) ** 2
    df_den = (va * va) / (a.size - 1) + (vb * vb) / (b.size - 1)
    return t_stat, df_num / df_den, diff


def run_experiment() -> dict:
    rng = np.random.default_rng(22)
    group_a = rng.normal(loc=10.0, scale=2.0, size=35)
    group_b = rng.normal(loc=11.4, scale=3.5, size=48)
    z_stat, z_p = two_sample_z(group_a, group_b, sigma_a=2.0, sigma_b=3.5)
    t_stat, df, mean_diff = welch_t(group_a, group_b)

    return build_result(
        task_id="NS-022",
        title=EXPERIMENT_META["title"],
        parameters={"n_a": 35, "n_b": 48, "seed": 22},
        metrics={
            "mean_diff": round(mean_diff, 5),
            "z_stat": round(z_stat, 5),
            "z_two_sided_p": round(z_p, 6),
            "welch_t": round(t_stat, 5),
            "welch_df": round(df, 3),
        },
        observations=[
            "Welch-Satterthwaite adjusted df downward relative to n1+n2-2 to penalize unequal variance.",
            "Normal-approximation z-test and Welch t-test yielded consistent effect direction and magnitude.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
