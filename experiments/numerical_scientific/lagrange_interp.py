"""Lagrange polynomial interpolation and Runge oscillation demonstration."""

from __future__ import annotations

import math

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-014",
    "title": "Lagrange Polynomial Interpolation",
    "category": "numerical_scientific",
    "problem_statement": (
        "Construct the unique degree-(n-1) polynomial passing through n distinct nodes "
        "and contrast equispaced versus Chebyshev node placement on Runge's function."
    ),
    "explanation": (
        "Lagrange interpolation expresses P(x) as a sum of y_i L_i(x), where each basis "
        "polynomial L_i equals 1 at x_i and 0 at all other nodes. Chebyshev nodes cluster "
        "near interval endpoints to suppress boundary oscillation (Runge phenomenon)."
    ),
    "time_complexity": "O(n^2) per evaluation point",
    "space_complexity": "O(n) node storage",
    "applications": [
        "High-order spectral element basis functions on Chebyshev/Lobatto grids",
        "Shamir secret sharing polynomial reconstruction over finite fields",
        "Exact recovery of low-degree polynomials from sparse samples",
    ],
    "limitations": [
        "High-degree equispaced interpolation suffers severe boundary overshoot.",
        "Direct evaluation is O(n^2); barycentric form is preferred for repeated queries.",
    ],
    "example_input": "Runge f(x) = 1 / (1 + 25 x^2) with 11 equispaced vs Chebyshev nodes",
    "example_output": "chebyshev_max_err << equispaced_max_err",
}


def lagrange_eval(xs: list[float], ys: list[float], x: float) -> float:
    """Evaluate the Lagrange interpolating polynomial through (xs, ys) at x."""
    n = len(xs)
    if n == 0 or n != len(ys):
        raise ValueError("xs and ys must be non-empty and equal length")
    total = 0.0
    for i in range(n):
        basis = 1.0
        xi = xs[i]
        for j in range(n):
            if i != j:
                denom = xi - xs[j]
                if denom == 0.0:
                    raise ValueError("interpolation nodes must be distinct")
                basis *= (x - xs[j]) / denom
        total += ys[i] * basis
    return total


def chebyshev_nodes(n: int, a: float = -1.0, b: float = 1.0) -> list[float]:
    return [
        0.5 * (a + b) + 0.5 * (b - a) * math.cos((2 * k + 1) * math.pi / (2 * n))
        for k in range(n)
    ]


def run_experiment() -> dict:
    def runge(x: float) -> float:
        return 1.0 / (1.0 + 25.0 * x * x)

    n = 11
    eq_x = [-1.0 + 2.0 * i / (n - 1) for i in range(n)]
    eq_y = [runge(x) for x in eq_x]
    ch_x = chebyshev_nodes(n, -1.0, 1.0)
    ch_y = [runge(x) for x in ch_x]
    grid = [-1.0 + 2.0 * i / 100 for i in range(101)]
    eq_err = max(abs(lagrange_eval(eq_x, eq_y, x) - runge(x)) for x in grid)
    ch_err = max(abs(lagrange_eval(ch_x, ch_y, x) - runge(x)) for x in grid)

    return build_result(
        task_id="NS-014",
        title=EXPERIMENT_META["title"],
        parameters={"node_count": n, "interval": [-1.0, 1.0]},
        metrics={
            "equispaced_max_error": round(eq_err, 6),
            "chebyshev_max_error": round(ch_err, 6),
            "error_reduction_factor": round(eq_err / max(ch_err, 1e-16), 2),
        },
        observations=[
            "Equispaced nodes showed pronounced boundary oscillations on Runge's function.",
            "Chebyshev node clustering cut the maximum interpolation error dramatically.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
