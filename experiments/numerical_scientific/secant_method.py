"""Derivative-free secant method root finder."""

from __future__ import annotations

import math
from collections.abc import Callable

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-003",
    "title": "Secant Root Finder",
    "category": "numerical_scientific",
    "problem_statement": (
        "Find a root of a scalar function without evaluating analytic derivatives "
        "by replacing the tangent slope with a two-point finite secant."
    ),
    "explanation": (
        "The secant method updates x_{k+1} = x_k - f(x_k) * (x_k - x_{k-1}) / "
        "(f(x_k) - f(x_{k-1})). Requiring only one new function evaluation per step, "
        "it achieves superlinear convergence of order phi = (1 + sqrt(5)) / 2 ~ 1.618."
    ),
    "time_complexity": "O(log(1 / tol) / log(phi)) function evaluations",
    "space_complexity": "O(k) for the iterate log of length k",
    "applications": [
        "Root finding on black-box simulations without analytic Jacobians",
        "Option pricing solvers minimizing function evaluation cost",
        "Fallback accelerator paired with bracketing methods (Brent/Dekker family)",
    ],
    "limitations": [
        "Not guaranteed to remain bracketed; iterates can jump outside the target interval.",
        "Stalls or divides by zero when f(x_k) and f(x_{k-1}) are nearly equal.",
    ],
    "example_input": "f(x) = cos(x) - x, x0=0.5, x1=1.0, tol=1e-11",
    "example_output": "root=0.739085133215, iterations=5",
}


def secant_solve(
    func: Callable[[float], float],
    x0: float,
    x1: float,
    tol: float = 1e-11,
    max_iter: int = 50,
    min_denom: float = 1e-15,
) -> tuple[float, list[float]]:
    """Find a root of func using the secant recurrence from x0 and x1."""
    x_prev, x_curr = float(x0), float(x1)
    f_prev, f_curr = func(x_prev), func(x_curr)
    history = [x_prev, x_curr]
    for _ in range(max_iter):
        if abs(f_curr) <= tol:
            return x_curr, history
        denom = f_curr - f_prev
        if abs(denom) < min_denom:
            raise ZeroDivisionError("secant denominator near zero")
        x_next = x_curr - f_curr * (x_curr - x_prev) / denom
        history.append(x_next)
        x_prev, f_prev = x_curr, f_curr
        x_curr, f_curr = x_next, func(x_next)
        if abs(x_curr - x_prev) <= tol:
            return x_curr, history
    return x_curr, history


def run_experiment() -> dict:
    def dottie(x: float) -> float:
        return math.cos(x) - x

    root, history = secant_solve(dottie, 0.5, 1.0, tol=1e-11)
    return build_result(
        task_id="NS-003",
        title=EXPERIMENT_META["title"],
        parameters={"x0": 0.5, "x1": 1.0, "tol": 1e-11},
        metrics={
            "root": round(root, 12),
            "residual": abs(dottie(root)),
            "iterations": len(history) - 2,
            "function_evaluations": len(history),
            "theoretical_order": round(0.5 * (1.0 + math.sqrt(5.0)), 6),
        },
        observations=[
            "Converged superlinearly to the Dottie number without needing -sin(x) - 1.",
            "Used only one fresh function evaluation per step after the initial pair.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
