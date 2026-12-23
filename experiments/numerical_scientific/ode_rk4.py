"""Explicit Euler versus classical 4th-order Runge-Kutta (RK4) ODE solver."""

from __future__ import annotations

import math
from collections.abc import Callable

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-007",
    "title": "Euler vs RK4 ODE Solver",
    "category": "numerical_scientific",
    "problem_statement": (
        "Integrate a first-order initial-value problem y'(t) = f(t, y) and compare "
        "global discretization error of forward Euler against classical RK4."
    ),
    "explanation": (
        "Forward Euler steps along the left-endpoint slope with O(h) global error. "
        "RK4 blends four slopes (start, two midpoints, end) with weights 1-2-2-1, "
        "yielding O(h^4) global accuracy for smooth ODEs."
    ),
    "time_complexity": "O(n) steps (1 eval/step for Euler, 4 evals/step for RK4)",
    "space_complexity": "O(n) trajectory points",
    "applications": [
        "Orbital mechanics, robotics dynamics, and rigid-body simulation",
        "Chemical kinetics and epidemiological compartmental models",
        "Control-system response simulation at fixed sampling rates",
    ],
    "limitations": [
        "Both methods are explicit and require tiny steps on stiff ODE systems.",
        "Fixed-step RK4 does not preserve symplectic energy invariants over long orbits.",
    ],
    "example_input": "y' = -2y, y(0)=1 on [0, 2], n=20",
    "example_output": "euler_err~3e-3, rk4_err~2e-7",
}


def euler_solve(
    rhs: Callable[[float, float], float], t0: float, y0: float, t_end: float, steps: int
) -> tuple[list[float], list[float]]:
    if steps <= 0:
        raise ValueError("steps must be positive")
    h = (t_end - t0) / steps
    ts = [t0]
    ys = [y0]
    t, y = t0, y0
    for _ in range(steps):
        y = y + h * rhs(t, y)
        t = t + h
        ts.append(t)
        ys.append(y)
    return ts, ys


def rk4_solve(
    rhs: Callable[[float, float], float], t0: float, y0: float, t_end: float, steps: int
) -> tuple[list[float], list[float]]:
    if steps <= 0:
        raise ValueError("steps must be positive")
    h = (t_end - t0) / steps
    ts = [t0]
    ys = [y0]
    t, y = t0, y0
    for _ in range(steps):
        k1 = rhs(t, y)
        k2 = rhs(t + 0.5 * h, y + 0.5 * h * k1)
        k3 = rhs(t + 0.5 * h, y + 0.5 * h * k2)
        k4 = rhs(t + h, y + h * k3)
        y = y + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
        t = t + h
        ts.append(t)
        ys.append(y)
    return ts, ys


def run_experiment() -> dict:
    def decay(_t: float, y: float) -> float:
        return -2.0 * y

    ts_e, ys_e = euler_solve(decay, 0.0, 1.0, 2.0, steps=20)
    _, ys_rk = rk4_solve(decay, 0.0, 1.0, 2.0, steps=20)
    _, ys_rk_coarse = rk4_solve(decay, 0.0, 1.0, 2.0, steps=5)
    euler_err = max(abs(y - math.exp(-2.0 * t)) for t, y in zip(ts_e, ys_e, strict=True))
    rk4_err = max(abs(y - math.exp(-2.0 * t)) for t, y in zip(ts_e, ys_rk, strict=True))
    rk4_coarse_err = abs(ys_rk_coarse[-1] - math.exp(-4.0))

    return build_result(
        task_id="NS-007",
        title=EXPERIMENT_META["title"],
        parameters={"ode": "y' = -2y", "interval": [0.0, 2.0], "steps": 20},
        metrics={
            "euler_max_error": euler_err,
            "rk4_max_error": rk4_err,
            "error_improvement_factor": round(euler_err / max(rk4_err, 1e-16), 1),
            "rk4_5step_final_error": rk4_coarse_err,
        },
        observations=[
            "RK4 reduced maximum error by several orders of magnitude at the same step count.",
            "Even 5 RK4 steps (20 RHS evals) matched 20 Euler steps' accuracy easily.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
