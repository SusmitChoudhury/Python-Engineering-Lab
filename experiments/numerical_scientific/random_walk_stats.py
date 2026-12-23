"""1D and 2D symmetric random walk RMS displacement scaling analysis."""

from __future__ import annotations

import math

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-021",
    "title": "1D/2D Random Walk RMS Displacement",
    "category": "numerical_scientific",
    "problem_statement": (
        "Simulate ensembles of symmetric 1D and 2D lattice random walks and verify "
        "diffusive root-mean-square (RMS) scaling r_rms ~ sqrt(N)."
    ),
    "explanation": (
        "With independent unit-length zero-mean steps, variance accumulates linearly "
        "as Var(X_N) = N, so the RMS distance sqrt(E[||X_N||^2]) equals sqrt(N) in both "
        "1D (+/-1) and 2D (+/-e_x, +/-e_y) lattice walks."
    ),
    "time_complexity": "O(trials * steps) vectorized simulation",
    "space_complexity": "O(trials * steps) random step matrix",
    "applications": [
        "Brownian diffusion and polymer end-to-end length modeling",
        "Option pricing foundations and stochastic drift intuition",
        "Monte Carlo sanity check for random-number generator independence",
    ],
    "limitations": [
        "Finite ensemble size introduces sampling error of order O(1 / sqrt(trials)).",
        "Assumes uncorrelated, isotropic unit steps without absorbing boundaries.",
    ],
    "example_input": "trials=4000, steps=100, seed=21",
    "example_output": "rms_1d~10.0, rms_2d~10.0 (theoretical sqrt(100)=10.0)",
}


def simulate_walk_1d(trials: int, steps: int, seed: int = 0) -> np.ndarray:
    if trials <= 0 or steps <= 0:
        raise ValueError("trials and steps must be positive")
    rng = np.random.default_rng(seed)
    moves = rng.choice(np.array([-1.0, 1.0]), size=(trials, steps))
    return np.sum(moves, axis=1)


def simulate_walk_2d(trials: int, steps: int, seed: int = 0) -> np.ndarray:
    if trials <= 0 or steps <= 0:
        raise ValueError("trials and steps must be positive")
    rng = np.random.default_rng(seed)
    dirs = np.array([[1.0, 0.0], [-1.0, 0.0], [0.0, 1.0], [0.0, -1.0]])
    idx = rng.integers(0, 4, size=(trials, steps))
    return np.sum(dirs[idx], axis=1)


def rms_displacement(positions: np.ndarray) -> float:
    arr = np.asarray(positions, dtype=np.float64)
    sq_dist = arr * arr if arr.ndim == 1 else np.sum(arr * arr, axis=1)
    return float(np.sqrt(np.mean(sq_dist)))


def run_experiment() -> dict:
    trials, steps = 4000, 100
    pos_1d = simulate_walk_1d(trials, steps, seed=21)
    pos_2d = simulate_walk_2d(trials, steps, seed=22)
    rms_1d = rms_displacement(pos_1d)
    rms_2d = rms_displacement(pos_2d)
    expected = math.sqrt(steps)

    return build_result(
        task_id="NS-021",
        title=EXPERIMENT_META["title"],
        parameters={"trials": trials, "steps": steps},
        metrics={
            "theoretical_rms": expected,
            "rms_1d": round(rms_1d, 4),
            "rms_2d": round(rms_2d, 4),
            "mean_1d": round(float(np.mean(pos_1d)), 4),
            "relative_error_1d": round(abs(rms_1d - expected) / expected, 4),
            "relative_error_2d": round(abs(rms_2d - expected) / expected, 4),
        },
        observations=[
            "Both 1D and 2D unit-step walks obeyed Einstein diffusive scaling RMS ~ sqrt(N).",
            "Sample mean displacement remained close to zero by symmetry.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
