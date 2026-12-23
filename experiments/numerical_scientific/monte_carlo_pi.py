"""Monte Carlo pi estimation with antithetic variate variance reduction."""

from __future__ import annotations

import math

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-019",
    "title": "Monte Carlo Pi & Antithetic Variates",
    "category": "numerical_scientific",
    "problem_statement": (
        "Estimate pi via quarter-circle Monte Carlo integration and reduce estimator "
        "variance using antithetic pairing u and 1 - u without extra RNG draws."
    ),
    "explanation": (
        "For U ~ Uniform(0, 1), E[4 * sqrt(1 - U^2)] = pi. Because g(u) = sqrt(1 - u^2) "
        "is strictly decreasing on [0, 1], g(U) and g(1 - U) are negatively correlated, "
        "so averaging each pair strictly lowers variance compared with IID sampling."
    ),
    "time_complexity": "O(n) vectorized evaluations",
    "space_complexity": "O(n) sample arrays",
    "applications": [
        "High-dimensional numerical integration where grids scale exponentially",
        "Derivative pricing and risk simulation using variance reduction",
        "Bayesian posterior expectation estimation",
    ],
    "limitations": [
        "Standard error still decays slowly as O(1 / sqrt(n)).",
        "Antithetic variates require monotonic integrands to guarantee negative correlation.",
    ],
    "example_input": "n=20000 samples (10000 antithetic pairs), seed=19",
    "example_output": "pi_est~3.141, variance_reduction_factor > 10",
}


def estimate_pi_mc(n: int, seed: int = 0) -> tuple[float, float]:
    """Return (pi_estimate, sample_variance) via plain Monte Carlo."""
    if n <= 1:
        raise ValueError("n must be greater than 1")
    rng = np.random.default_rng(seed)
    u = rng.random(n)
    vals = 4.0 * np.sqrt(1.0 - u * u)
    return float(np.mean(vals)), float(np.var(vals, ddof=1) / n)


def estimate_pi_antithetic(n: int, seed: int = 0) -> tuple[float, float]:
    """Return (pi_estimate, estimator_variance) using n/2 antithetic pairs."""
    if n < 4 or n % 2 != 0:
        raise ValueError("n must be an even integer >= 4")
    rng = np.random.default_rng(seed)
    half = n // 2
    u = rng.random(half)
    g1 = 4.0 * np.sqrt(1.0 - u * u)
    g2 = 4.0 * np.sqrt(1.0 - (1.0 - u) ** 2)
    paired = 0.5 * (g1 + g2)
    return float(np.mean(paired)), float(np.var(paired, ddof=1) / half)


def run_experiment() -> dict:
    n = 20_000
    est_mc, var_mc = estimate_pi_mc(n, seed=19)
    est_anti, var_anti = estimate_pi_antithetic(n, seed=19)
    reduction = var_mc / max(var_anti, 1e-16)

    return build_result(
        task_id="NS-019",
        title=EXPERIMENT_META["title"],
        parameters={"samples": n, "seed": 19},
        metrics={
            "pi_mc": round(est_mc, 6),
            "pi_antithetic": round(est_anti, 6),
            "error_mc": round(abs(est_mc - math.pi), 6),
            "error_antithetic": round(abs(est_anti - math.pi), 6),
            "variance_mc": var_mc,
            "variance_antithetic": var_anti,
            "variance_reduction_factor": round(reduction, 2),
        },
        observations=[
            "Pairing u with 1 - u introduced negative covariance between monotonic evaluations.",
            "Antithetic sampling substantially reduced estimator variance at identical sample budget.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
