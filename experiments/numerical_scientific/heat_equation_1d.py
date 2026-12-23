"""Explicit FTCS finite-difference solver for the 1D heat diffusion equation."""

from __future__ import annotations

import math

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-027",
    "title": "Explicit 1D Heat Diffusion PDE",
    "category": "numerical_scientific",
    "problem_statement": (
        "Simulate 1D thermal diffusion u_t = alpha * u_xx with Dirichlet zero boundary "
        "conditions using the FTCS explicit finite-difference scheme and verify analytic decay."
    ),
    "explanation": (
        "Forward-time central-space discretization updates u_i^{n+1} = u_i^n + r * "
        "(u_{i-1}^n - 2 u_i^n + u_{i+1}^n) where r = alpha * dt / dx^2. Von Neumann "
        "stability requires the Courant diffusion number r <= 0.5."
    ),
    "time_complexity": "O(n_steps * n_grid) vectorized updates",
    "space_complexity": "O(n_grid) spatial field array",
    "applications": [
        "Thermal conduction modeling across rods, walls, and battery cells",
        "Option pricing transformations (Black-Scholes reduced to heat equation)",
        "1D chemical concentration and isotropic smoothing diffusion",
    ],
    "limitations": [
        "Explicit stability limit dt <= dx^2 / (2 alpha) forces small steps on fine grids.",
        "Implicit Crank-Nicolson or backward Euler is needed for stiff diffusion problems.",
    ],
    "example_input": "u(x,0)=sin(pi*x) on [0,1], alpha=0.1, nx=25, t_end=0.5",
    "example_output": "max_error vs exp(-0.1*pi^2*0.5)*sin(pi*x) < 1e-3",
}


def solve_heat_1d(
    nx: int = 25,
    alpha: float = 0.1,
    t_end: float = 0.5,
    courant: float = 0.4,
) -> tuple[np.ndarray, np.ndarray, float, int]:
    """Return (x_grid, u_final, actual_r, n_steps) for u(x,0)=sin(pi*x)."""
    if nx < 5 or alpha <= 0.0 or not (0.0 < courant <= 0.5):
        raise ValueError("require nx>=5, alpha>0, and 0 < courant <= 0.5")
    x = np.linspace(0.0, 1.0, nx)
    dx = x[1] - x[0]
    dt_max = courant * dx * dx / alpha
    n_steps = math.ceil(t_end / dt_max)
    dt = t_end / n_steps
    r = alpha * dt / (dx * dx)
    u = np.sin(math.pi * x)
    u[0] = 0.0
    u[-1] = 0.0
    for _ in range(n_steps):
        u_new = u.copy()
        u_new[1:-1] = u[1:-1] + r * (u[:-2] - 2.0 * u[1:-1] + u[2:])
        u = u_new
    return x, u, float(r), n_steps


def run_experiment() -> dict:
    alpha, t_end = 0.1, 0.5
    x, u_num, r_val, n_steps = solve_heat_1d(nx=25, alpha=alpha, t_end=t_end, courant=0.4)
    u_exact = np.exp(-alpha * math.pi * math.pi * t_end) * np.sin(math.pi * x)
    max_err = float(np.max(np.abs(u_num - u_exact)))

    return build_result(
        task_id="NS-027",
        title=EXPERIMENT_META["title"],
        parameters={"nx": 25, "alpha": alpha, "t_end": t_end},
        metrics={
            "diffusion_number_r": round(r_val, 4),
            "stable_under_half": r_val <= 0.5,
            "time_steps": n_steps,
            "max_error_vs_exact": round(max_err, 6),
            "midpoint_temperature": round(float(u_num[len(u_num) // 2]), 6),
        },
        observations=[
            "Keeping r = alpha * dt / dx^2 <= 0.5 preserved monotonic decay with zero oscillation.",
            "Explicit solution tracked the analytic eigenmode exp(-alpha * pi^2 * t) * sin(pi * x).",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
