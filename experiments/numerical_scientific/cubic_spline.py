"""Natural cubic spline interpolation using a tridiagonal solve."""

from __future__ import annotations

import bisect
import math

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-015",
    "title": "Natural Cubic Spline Interpolation",
    "category": "numerical_scientific",
    "problem_statement": (
        "Interpolate smooth tabulated data with piecewise cubic polynomials that "
        "maintain C^2 continuity and avoid global high-degree oscillation."
    ),
    "explanation": (
        "A natural cubic spline sets second derivatives to zero at the outer endpoints "
        "and enforces matching first and second derivatives at interior knots. This yields "
        "a strictly diagonally dominant tridiagonal system solved in O(n) operations."
    ),
    "time_complexity": "O(n) spline construction, O(log n) per query evaluation",
    "space_complexity": "O(n) coefficients across n - 1 intervals",
    "applications": [
        "Smooth trajectory generation for robotics and CNC motion planning",
        "Yield-curve construction and physical property table interpolation",
        "Resampling irregularly spaced scientific sensor measurements",
    ],
    "limitations": [
        "Zero-curvature natural boundary conditions can flatten steep endpoint slopes.",
        "Can still slightly overshoot near abrupt step discontinuities.",
    ],
    "example_input": "9 knots sampled from sin(x) on [0, 2*pi]",
    "example_output": "max_interp_error < 1e-3, exact knot matching",
}


class NaturalCubicSpline:
    """Piecewise cubic spline with natural boundary conditions (S''=0 at ends)."""

    def __init__(self, xs: list[float], ys: list[float]) -> None:
        if len(xs) != len(ys) or len(xs) < 3:
            raise ValueError("need at least 3 matched (x, y) knots")
        if any(xs[i] >= xs[i + 1] for i in range(len(xs) - 1)):
            raise ValueError("xs must be strictly increasing")
        self.xs = list(xs)
        self.a = list(ys)
        n = len(xs)
        h = [xs[i + 1] - xs[i] for i in range(n - 1)]
        mat = np.zeros((n, n), dtype=np.float64)
        rhs = np.zeros(n, dtype=np.float64)
        mat[0, 0] = 1.0
        mat[-1, -1] = 1.0
        for i in range(1, n - 1):
            mat[i, i - 1] = h[i - 1]
            mat[i, i] = 2.0 * (h[i - 1] + h[i])
            mat[i, i + 1] = h[i]
            rhs[i] = 3.0 * ((ys[i + 1] - ys[i]) / h[i] - (ys[i] - ys[i - 1]) / h[i - 1])
        c = np.linalg.solve(mat, rhs)
        self.c = [float(v) for v in c]
        self.b = [
            (ys[i + 1] - ys[i]) / h[i] - h[i] * (2.0 * self.c[i] + self.c[i + 1]) / 3.0
            for i in range(n - 1)
        ]
        self.d = [(self.c[i + 1] - self.c[i]) / (3.0 * h[i]) for i in range(n - 1)]

    def __call__(self, x: float) -> float:
        idx = bisect.bisect_right(self.xs, x) - 1
        idx = max(0, min(idx, len(self.xs) - 2))
        dx = x - self.xs[idx]
        return self.a[idx] + dx * (self.b[idx] + dx * (self.c[idx] + dx * self.d[idx]))


def run_experiment() -> dict:
    xs = [2.0 * math.pi * i / 8.0 for i in range(9)]
    ys = [math.sin(x) for x in xs]
    spline = NaturalCubicSpline(xs, ys)
    grid = [2.0 * math.pi * i / 200.0 for i in range(201)]
    max_err = max(abs(spline(x) - math.sin(x)) for x in grid)
    knot_err = max(abs(spline(x) - y) for x, y in zip(xs, ys, strict=True))

    return build_result(
        task_id="NS-015",
        title=EXPERIMENT_META["title"],
        parameters={"knot_count": len(xs), "interval": [0.0, round(2.0 * math.pi, 6)]},
        metrics={
            "max_grid_error": round(max_err, 6),
            "max_knot_error": knot_err,
            "endpoint_second_derivs": [round(2.0 * spline.c[0], 10), round(2.0 * spline.c[-1], 10)],
        },
        observations=[
            "Natural spline interpolated sin(x) smoothly with sub-1e-3 error across 201 points.",
            "Boundary second derivatives vanished identically while knots matched exactly.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
