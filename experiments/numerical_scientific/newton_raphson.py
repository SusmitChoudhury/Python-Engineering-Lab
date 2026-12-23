"""Newton-Raphson root solver with quadratic convergence diagnostics."""

from __future__ import annotations

import math
from collections.abc import Callable

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-002",
    "title": "Newton-Raphson Root Solver",
    "category": "numerical_scientific",
    "problem_statement": (
        "Compute a root of a differentiable scalar function rapidly using tangent-line "
        "updates and inspect the iteration-by-iteration error ratio."
    ),
    "explanation": (
        "Starting at x0, Newton-Raphson iterates x_{k+1} = x_k - f(x_k) / f'(x_k). "
        "Near a simple root where f'(r) != 0, error shrinks quadratically, roughly "
        "doubling correct decimal digits on each step."
    ),
    "time_complexity": "O(log log(1 / tol)) iterations near a simple root",
    "space_complexity": "O(k) for the iterate history of length k",
    "applications": [
        "Fast square-root and reciprocal hardware/software approximations",
        "Nonlinear equation solving inside physics and circuit simulators",
        "Maximum-likelihood estimation via score-function root finding",
    ],
    "limitations": [
        "Requires an analytic or reliable derivative and fails when f'(x) approaches zero.",
        "Can diverge or cycle without bracketing or damping when x0 is far from the root.",
    ],
    "example_input": "f(x) = x^2 - 2, x0=1.5, tol=1e-12",
    "example_output": "root=1.414213562373, iterations=4",
}


def newton_solve(
    func: Callable[[float], float],
    deriv: Callable[[float], float],
    x0: float,
    tol: float = 1e-12,
    max_iter: int = 50,
    min_deriv: float = 1e-14,
) -> tuple[float, list[float]]:
    """Run Newton-Raphson from x0 and return (root, iterate_history)."""
    x = float(x0)
    history = [x]
    for _ in range(max_iter):
        fx = func(x)
        if abs(fx) <= tol:
            return x, history
        dfx = deriv(x)
        if abs(dfx) < min_deriv:
            raise ZeroDivisionError("derivative near zero during Newton iteration")
        x_next = x - fx / dfx
        history.append(x_next)
        if abs(x_next - x) <= tol:
            return x_next, history
        x = x_next
    return x, history


def run_experiment() -> dict:
    root, history = newton_solve(lambda x: x * x - 2.0, lambda x: 2.0 * x, x0=1.5, tol=1e-12)
    errors = [abs(val - math.sqrt(2.0)) for val in history]
    ratios = [
        errors[i + 1] / (errors[i] * errors[i])
        for i in range(len(errors) - 1)
        if errors[i] > 1e-10
    ]

    return build_result(
        task_id="NS-002",
        title=EXPERIMENT_META["title"],
        parameters={"x0": 1.5, "tol": 1e-12, "target": "sqrt(2)"},
        metrics={
            "root": root,
            "abs_error": abs(root - math.sqrt(2.0)),
            "iterations": len(history) - 1,
            "quadratic_ratio_sample": [round(r, 6) for r in ratios],
        },
        observations=[
            "Error roughly squared per step, reaching 1e-12 precision in a handful of iterations.",
            "Observed e_{k+1}/e_k^2 converges toward |f''(r) / (2 f'(r))| = 1 / (2 sqrt(2)).",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
