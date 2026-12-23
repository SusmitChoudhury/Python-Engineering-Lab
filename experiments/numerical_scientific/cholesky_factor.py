"""Cholesky L L^T decomposition for symmetric positive-definite matrices."""

from __future__ import annotations

import math

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-010",
    "title": "Cholesky SPD Decomposition",
    "category": "numerical_scientific",
    "problem_statement": (
        "Factor a symmetric positive-definite (SPD) matrix A into L L^T to solve "
        "normal equations and test positive definiteness in half the cost of LU."
    ),
    "explanation": (
        "Cholesky computes lower-triangular L directly via square roots on the diagonal "
        "and dot-product subtractions below it. No pivoting is required for SPD matrices, "
        "and a non-positive radicand certifies that A is not positive definite."
    ),
    "time_complexity": "O(n^3 / 3) operations (about half of general LU)",
    "space_complexity": "O(n^2) for triangular factor L",
    "applications": [
        "Gaussian process covariance factorization and multivariate sampling",
        "Least-squares normal equations and Kalman filter updates",
        "Finite-element structural stiffness matrix solves",
    ],
    "limitations": [
        "Applicable only to symmetric (or Hermitian) positive-definite matrices.",
        "Forming A^T A explicitly squares the condition number relative to QR.",
    ],
    "example_input": "4x4 SPD covariance matrix A",
    "example_output": "||L L^T - A||_inf < 1e-14, logdet exact",
}


def cholesky_decompose(a: np.ndarray, tol: float = 1e-12) -> np.ndarray:
    """Compute lower-triangular L such that A = L @ L.T for SPD matrix A."""
    mat = np.asarray(a, dtype=np.float64)
    if mat.ndim != 2 or mat.shape[0] != mat.shape[1]:
        raise ValueError("A must be a square 2D matrix")
    if not np.allclose(mat, mat.T, atol=1e-10):
        raise ValueError("A must be symmetric")
    n = mat.shape[0]
    lower = np.zeros((n, n), dtype=np.float64)
    for i in range(n):
        for j in range(i + 1):
            acc = float(np.dot(lower[i, :j], lower[j, :j]))
            if i == j:
                diag = mat[i, i] - acc
                if diag <= tol:
                    raise ValueError("matrix is not positive definite")
                lower[i, j] = math.sqrt(diag)
            else:
                lower[i, j] = (mat[i, j] - acc) / lower[j, j]
    return lower


def cholesky_solve(lower: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Solve L L^T x = b given Cholesky factor L."""
    n = lower.shape[0]
    y = np.zeros(n, dtype=np.float64)
    for i in range(n):
        y[i] = (b[i] - np.dot(lower[i, :i], y[:i])) / lower[i, i]
    x = np.zeros(n, dtype=np.float64)
    for i in range(n - 1, -1, -1):
        x[i] = (y[i] - np.dot(lower[i + 1 :, i], x[i + 1 :])) / lower[i, i]
    return x


def run_experiment() -> dict:
    rng = np.random.default_rng(42)
    raw = rng.normal(size=(4, 4))
    spd = raw @ raw.T + 2.0 * np.eye(4)
    b = np.array([1.0, -2.0, 0.5, 3.0], dtype=np.float64)
    lower = cholesky_decompose(spd)
    solved = cholesky_solve(lower, b)
    logdet = 2.0 * float(np.sum(np.log(np.diag(lower))))
    _, logdet_ref = np.linalg.slogdet(spd)

    return build_result(
        task_id="NS-010",
        title=EXPERIMENT_META["title"],
        parameters={"matrix_shape": [4, 4], "seed": 42},
        metrics={
            "reconstruction_error_inf": float(np.linalg.norm(lower @ lower.T - spd, ord=np.inf)),
            "solve_error_vs_numpy": float(
                np.linalg.norm(solved - np.linalg.solve(spd, b), ord=np.inf)
            ),
            "logdet_error": abs(logdet - float(logdet_ref)),
        },
        observations=[
            "Lower-triangular factor reconstructed the SPD covariance matrix to machine precision.",
            "Log-determinant computed as 2 * sum(log(diag(L))) avoided overflow risk.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
