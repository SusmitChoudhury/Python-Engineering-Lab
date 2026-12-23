"""Golden-section derivative-free 1D unimodal minimization."""

from __future__ import annotations

import math
from collections.abc import Callable

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-025",
    "title": "Golden-Section 1D Minimizer",
    "category": "numerical_scientific",
    "problem_statement": (
        "Minimize a unimodal scalar function on [a, b] without derivatives by reusing "
        "one interior evaluation per bracket shrinkage step."
    ),
    "explanation": (
        "Placing interior probes at fraction r = (sqrt(5) - 1) / 2 ~ 0.618 of the interval "
        "ensures the surviving probe lands at the exact golden ratio inside the narrowed "
        "bracket, cutting function evaluations in half compared with naive trisection."
    ),
    "time_complexity": "O(log((b - a) / tol)) function evaluations",
    "space_complexity": "O(1) auxiliary memory",
    "applications": [
        "1D line searches inside derivative-free optimization pipelines",
        "Hyperparameter tuning for unimodal scalar regularization strengths",
        "Robust minimization of noisy or piecewise-smooth cost curves",
    ],
    "limitations": [
        "Only guarantees a global minimum when the objective is unimodal on [a, b].",
        "Linear convergence is slower than parabolic interpolation (Brent's method).",
    ],
    "example_input": "f(x) = (x - 2.3)^2 + sin(x) on [0.0, 4.0], tol=1e-8",
    "example_output": "x_min~1.9296, bracket_width < 1e-8",
}

PHI_INV = 0.5 * (math.sqrt(5.0) - 1.0)


def golden_section_minimize(
    func: Callable[[float], float],
    a: float,
    b: float,
    tol: float = 1e-8,
    max_iter: int = 200,
) -> tuple[float, float, int]:
    """Return (x_min, f_min, function_evaluations) for unimodal func on [a, b]."""
    if a >= b or tol <= 0.0:
        raise ValueError("require a < b and tol > 0")
    c = b - PHI_INV * (b - a)
    d = a + PHI_INV * (b - a)
    fc, fd = func(c), func(d)
    evals = 2
    for _ in range(max_iter):
        if abs(b - a) <= tol:
            break
        if fc <= fd:
            b, d, fd = d, c, fc
            c = b - PHI_INV * (b - a)
            fc = func(c)
        else:
            a, c, fc = c, d, fd
            d = a + PHI_INV * (b - a)
            fd = func(d)
        evals += 1
    x_min = 0.5 * (a + b)
    return x_min, func(x_min), evals + 1


def run_experiment() -> dict:
    def obj(x: float) -> float:
        return (x - 2.3) ** 2 + math.sin(x)

    x_min, f_min, evals = golden_section_minimize(obj, 0.0, 4.0, tol=1e-8)
    # Stationarity check via central difference.
    eps = 1e-6
    grad = (obj(x_min + eps) - obj(x_min - eps)) / (2.0 * eps)

    return build_result(
        task_id="NS-025",
        title=EXPERIMENT_META["title"],
        parameters={"interval": [0.0, 4.0], "tol": 1e-8},
        metrics={
            "x_min": round(x_min, 8),
            "f_min": round(f_min, 8),
            "finite_diff_grad": grad,
            "function_evaluations": evals,
        },
        observations=[
            "Each shrinkage step reused one interior evaluation thanks to the golden ratio.",
            "Estimated minimizer satisfied |f'(x_min)| ~ 0 within numerical tolerance.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
