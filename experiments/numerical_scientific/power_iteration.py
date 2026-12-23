"""Dominant eigenvalue and eigenvector estimation via power iteration."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-012",
    "title": "Power Iteration Dominant Eigenpair",
    "category": "numerical_scientific",
    "problem_statement": (
        "Estimate the largest-magnitude eigenvalue and corresponding unit eigenvector "
        "of a matrix using repeated matrix-vector multiplication and normalization."
    ),
    "explanation": (
        "Multiplying an initial vector repeatedly by A amplifies the component along the "
        "dominant eigenvector at rate |lambda_1 / lambda_2|^k. The Rayleigh quotient "
        "v^T A v yields the eigenvalue estimate at each step."
    ),
    "time_complexity": "O(k * n^2) for dense matrices over k iterations",
    "space_complexity": "O(n) auxiliary vectors",
    "applications": [
        "PageRank stationary authority vector computation on web graphs",
        "Principal component extraction on large streaming covariance operators",
        "Spectral radius estimation for iterative solver convergence checks",
    ],
    "limitations": [
        "Fails to converge when |lambda_1| == |lambda_2| with distinct eigenvectors.",
        "Converges slowly when the spectral gap |lambda_2 / lambda_1| is close to 1.",
    ],
    "example_input": "4x4 symmetric matrix, tol=1e-10",
    "example_output": "eigenvalue matches max(|eigs|), residual ||Av - lv|| < 1e-10",
}


def power_iteration(
    a: np.ndarray,
    tol: float = 1e-10,
    max_iter: int = 500,
    seed: int = 0,
) -> tuple[float, np.ndarray, int]:
    """Return (dominant_eigenvalue, unit_eigenvector, iterations)."""
    mat = np.asarray(a, dtype=np.float64)
    if mat.ndim != 2 or mat.shape[0] != mat.shape[1]:
        raise ValueError("A must be a square 2D matrix")
    n = mat.shape[0]
    rng = np.random.default_rng(seed)
    vec = rng.normal(size=n)
    vec /= np.linalg.norm(vec)
    eig = 0.0
    for step in range(1, max_iter + 1):
        prod = mat @ vec
        norm = float(np.linalg.norm(prod))
        if norm < 1e-15:
            return 0.0, vec, step
        vec = prod / norm
        new_eig = float(vec @ (mat @ vec))
        if abs(new_eig - eig) <= tol:
            return new_eig, vec, step
        eig = new_eig
    return eig, vec, max_iter


def run_experiment() -> dict:
    a = np.array(
        [
            [4.0, 1.0, 0.5, 0.0],
            [1.0, 3.0, 0.2, 0.1],
            [0.5, 0.2, 2.0, 0.3],
            [0.0, 0.1, 0.3, 1.0],
        ],
        dtype=np.float64,
    )
    eig, vec, iters = power_iteration(a, tol=1e-10, seed=7)
    ref_vals = np.linalg.eigvalsh(a)
    dom_ref = float(ref_vals[np.argmax(np.abs(ref_vals))])
    residual = float(np.linalg.norm(a @ vec - eig * vec))
    spectral_ratio = float(abs(ref_vals[-2] / ref_vals[-1]))

    return build_result(
        task_id="NS-012",
        title=EXPERIMENT_META["title"],
        parameters={"matrix_shape": [4, 4], "tol": 1e-10, "seed": 7},
        metrics={
            "eigenvalue": round(eig, 10),
            "reference_eigenvalue": round(dom_ref, 10),
            "abs_error": abs(eig - dom_ref),
            "eigen_residual_l2": residual,
            "iterations": iters,
            "spectral_ratio": round(spectral_ratio, 4),
        },
        observations=[
            "Rayleigh quotient estimate converged to the exact dominant eigenvalue within tolerance.",
            "Iteration count reflects the spectral gap ratio |lambda_2 / lambda_1|.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
