"""Bisection root finding with full bracket convergence log."""

from __future__ import annotations

import math
from collections.abc import Callable

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-001",
    "title": "Bisection Root Finding",
    "category": "numerical_scientific",
    "problem_statement": (
        "Locate a root of a continuous scalar function on a sign-changing interval "
        "[a, b] while recording the bracket narrowing history."
    ),
    "explanation": (
        "By the Intermediate Value Theorem, if f(a) and f(b) have opposite signs, "
        "a root lies in (a, b). Each iteration evaluates the midpoint m = (a + b) / 2 "
        "and replaces the endpoint sharing the sign of f(m), halving the interval width."
    ),
    "time_complexity": "O(log((b - a) / tol)) function evaluations",
    "space_complexity": "O(log((b - a) / tol)) for the bracket log",
    "applications": [
        "Guaranteed initial bracketing before faster Newton or secant polish",
        "Implied volatility and internal rate of return root solving",
        "Engineering threshold calibration for monotonic responses",
    ],
    "limitations": [
        "Requires an initial bracket with f(a) * f(b) < 0 and misses even-multiplicity roots.",
        "Linear convergence rate (one binary digit per iteration) is slower than Newton-Raphson.",
    ],
    "example_input": "f(x) = x^3 - x - 2 on [1.0, 2.0], tol=1e-9",
    "example_output": "root=1.5213797068, iterations=30, |f(root)|<1e-9",
}


def bisection_solve(
    func: Callable[[float], float],
    a: float,
    b: float,
    tol: float = 1e-9,
    max_iter: int = 100,
) -> tuple[float, list[tuple[float, float, float]]]:
    """Find a root of func on [a, b] and return (root, bracket_log)."""
    if a >= b:
        raise ValueError("interval must satisfy a < b")
    if tol <= 0.0:
        raise ValueError("tol must be positive")
    fa, fb = func(a), func(b)
    if fa == 0.0:
        return a, [(a, b, fa)]
    if fb == 0.0:
        return b, [(a, b, fb)]
    if fa * fb > 0.0:
        raise ValueError("f(a) and f(b) must have opposite signs")

    log: list[tuple[float, float, float]] = []
    mid = 0.5 * (a + b)
    for _ in range(max_iter):
        mid = 0.5 * (a + b)
        fm = func(mid)
        log.append((a, b, fm))
        if abs(fm) <= tol or 0.5 * (b - a) <= tol:
            return mid, log
        if fa * fm < 0.0:
            b, fb = mid, fm
        else:
            a, fa = mid, fm
    return mid, log


def run_experiment() -> dict:
    def cubic(x: float) -> float:
        return x * x * x - x - 2.0

    root, log = bisection_solve(cubic, 1.0, 2.0, tol=1e-9)
    residual = abs(cubic(root))
    final_width = log[-1][1] - log[-1][0]
    theoretical_iters = math.ceil(math.log2(1.0 / 1e-9))

    return build_result(
        task_id="NS-001",
        title=EXPERIMENT_META["title"],
        parameters={"bracket": [1.0, 2.0], "tol": 1e-9, "max_iter": 100},
        metrics={
            "root": round(root, 10),
            "residual": residual,
            "iterations": len(log),
            "theoretical_bound": theoretical_iters,
            "final_width": final_width,
        },
        observations=[
            "Every iteration halved the bracket width deterministically without derivatives.",
            "Observed iteration count stayed within the theoretical ceil(log2((b-a)/tol)) bound.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
