"""Composite trapezoidal and Simpson numerical quadrature."""

from __future__ import annotations

import math
from collections.abc import Callable

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-005",
    "title": "Composite Trapezoidal & Simpson Quadrature",
    "category": "numerical_scientific",
    "problem_statement": (
        "Approximate definite integrals over [a, b] using piecewise linear trapezoidal "
        "panels and piecewise quadratic Simpson panels, comparing error orders."
    ),
    "explanation": (
        "Composite trapezoidal integration approximates curves with chords and has O(h^2) "
        "global error. Composite Simpson groups adjacent panel pairs into parabolas with "
        "weights 1-4-2-...-4-1, achieving O(h^4) error for smooth integrands."
    ),
    "time_complexity": "O(n) function evaluations for n panels",
    "space_complexity": "O(1) auxiliary memory",
    "applications": [
        "Area, work, and probability density integration without closed forms",
        "Baseline verification inside physics and engineering simulation tests",
        "Integrating tabulated experimental time-series measurements",
    ],
    "limitations": [
        "Uniform grids waste evaluations in flat regions and miss sharp peaks.",
        "Composite Simpson requires an even number of subintervals n.",
    ],
    "example_input": "integral of sin(x) on [0, pi], n=16",
    "example_output": "trap_err~6.4e-3, simpson_err~1.3e-5, exact=2.0",
}


def trapezoidal(func: Callable[[float], float], a: float, b: float, n: int) -> float:
    if n <= 0:
        raise ValueError("n must be positive")
    h = (b - a) / n
    total = 0.5 * (func(a) + func(b))
    for i in range(1, n):
        total += func(a + i * h)
    return total * h


def simpson(func: Callable[[float], float], a: float, b: float, n: int) -> float:
    if n <= 0 or n % 2 != 0:
        raise ValueError("n must be a positive even integer")
    h = (b - a) / n
    total = func(a) + func(b)
    for i in range(1, n):
        weight = 4.0 if i % 2 == 1 else 2.0
        total += weight * func(a + i * h)
    return total * h / 3.0


def run_experiment() -> dict:
    a, b, n = 0.0, math.pi, 16
    exact = 2.0
    trap_val = trapezoidal(math.sin, a, b, n)
    simp_val = simpson(math.sin, a, b, n)
    simp_2n = simpson(math.sin, a, b, 2 * n)
    order_ratio = abs(simp_val - exact) / max(abs(simp_2n - exact), 1e-16)

    return build_result(
        task_id="NS-005",
        title=EXPERIMENT_META["title"],
        parameters={"interval": [a, b], "n": n, "integrand": "sin(x)"},
        metrics={
            "exact": exact,
            "trapezoidal": trap_val,
            "simpson": simp_val,
            "trapezoidal_error": abs(trap_val - exact),
            "simpson_error": abs(simp_val - exact),
            "simpson_doubling_ratio": round(order_ratio, 2),
        },
        observations=[
            "Composite Simpson achieved far higher accuracy than trapezoidal at equal n.",
            "Doubling n shrunk Simpson error by ~16x, matching its O(h^4) convergence order.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
