"""Forward, central, and Richardson-extrapolated numerical differentiation."""

from __future__ import annotations

import math
from collections.abc import Callable

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-004",
    "title": "Numerical Differentiation Orders",
    "category": "numerical_scientific",
    "problem_statement": (
        "Estimate scalar derivatives using forward differences, central differences, "
        "and Richardson extrapolation while observing truncation versus round-off trade-offs."
    ),
    "explanation": (
        "Forward difference has O(h) truncation error, central difference cancels odd "
        "Taylor terms to achieve O(h^2), and one step of Richardson extrapolation "
        "(4 D(h/2) - D(h)) / 3 eliminates the leading h^2 term for O(h^4) accuracy."
    ),
    "time_complexity": "O(1) evaluations per derivative estimate",
    "space_complexity": "O(1) auxiliary memory",
    "applications": [
        "Finite-difference sensitivity checks and gradient verification",
        "Jacobian approximation in solvers lacking automatic differentiation",
        "Velocity and acceleration estimation from smooth sampled signals",
    ],
    "limitations": [
        "Very small step sizes amplify floating-point cancellation error.",
        "Finite differences amplify measurement noise on nonsmooth data.",
    ],
    "example_input": "f(x) = sin(x) at x=0.7 with h=1e-2",
    "example_output": "forward_err~3e-3, central_err~1e-5, richardson_err~1e-11",
}


def forward_diff(func: Callable[[float], float], x: float, h: float) -> float:
    if h <= 0.0:
        raise ValueError("step size h must be positive")
    return (func(x + h) - func(x)) / h


def central_diff(func: Callable[[float], float], x: float, h: float) -> float:
    if h <= 0.0:
        raise ValueError("step size h must be positive")
    return (func(x + h) - func(x - h)) / (2.0 * h)


def richardson_diff(func: Callable[[float], float], x: float, h: float) -> float:
    """Fourth-order derivative estimate from two central-difference steps."""
    d_full = central_diff(func, x, h)
    d_half = central_diff(func, x, 0.5 * h)
    return (4.0 * d_half - d_full) / 3.0


def run_experiment() -> dict:
    x0, h = 0.7, 1e-2
    exact = math.cos(x0)
    fwd = forward_diff(math.sin, x0, h)
    cen = central_diff(math.sin, x0, h)
    rich = richardson_diff(math.sin, x0, h)
    # Compare error reduction when h is halved for central difference.
    cen_half = central_diff(math.sin, x0, 0.5 * h)
    cen_ratio = abs(cen - exact) / max(abs(cen_half - exact), 1e-16)

    return build_result(
        task_id="NS-004",
        title=EXPERIMENT_META["title"],
        parameters={"x": x0, "h": h, "function": "sin(x)"},
        metrics={
            "exact": exact,
            "forward_error": abs(fwd - exact),
            "central_error": abs(cen - exact),
            "richardson_error": abs(rich - exact),
            "central_halving_ratio": round(cen_ratio, 3),
        },
        observations=[
            "Richardson extrapolation achieved orders-of-magnitude lower error at identical h.",
            "Halving h reduced central-difference error by roughly a factor of 4 (O(h^2)).",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
