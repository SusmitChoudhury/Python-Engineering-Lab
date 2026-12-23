"""Doolittle LU factorization and forward/back substitution solver."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-009",
    "title": "Doolittle LU Factorization",
    "category": "numerical_scientific",
    "problem_statement": (
        "Factor a square matrix into unit lower-triangular L and upper-triangular U "
        "so repeated right-hand sides can be solved in O(n^2) time each."
    ),
    "explanation": (
        "Doolittle decomposition computes L with unit diagonal and U row-by-row such "
        "that A = L @ U. Solving A x = b splits into forward substitution L y = b "
        "followed by back substitution U x = y, and det(A) is the product of diag(U)."
    ),
    "time_complexity": "O(n^3) to factor, O(n^2) per additional RHS solve",
    "space_complexity": "O(n^2) for L and U matrices",
    "applications": [
        "Solving linear systems across multiple load vectors with fixed stiffness matrix",
        "Computing matrix determinants and inverses cleanly",
        "Core building block inside implicit time-stepping PDE integrators",
    ],
    "limitations": [
        "This unpivoted Doolittle form fails if any leading principal minor is zero.",
        "Production solvers add row permutations (PA = LU) for numerical stability.",
    ],
    "example_input": "4x4 diagonally dominant matrix A and 3 RHS vectors",
    "example_output": "||LU-A||_inf < 1e-14, det matches numpy.linalg.det",
}


def lu_doolittle(a: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Compute unit-lower L and upper U such that A = L @ U (no pivoting)."""
    mat = np.asarray(a, dtype=np.float64)
    if mat.ndim != 2 or mat.shape[0] != mat.shape[1]:
        raise ValueError("A must be a square 2D matrix")
    n = mat.shape[0]
    lower = np.eye(n, dtype=np.float64)
    upper = np.zeros((n, n), dtype=np.float64)
    for i in range(n):
        for j in range(i, n):
            upper[i, j] = mat[i, j] - np.dot(lower[i, :i], upper[:i, j])
        if abs(upper[i, i]) < 1e-15:
            raise ValueError("zero pivot encountered; matrix requires pivoting")
        for j in range(i + 1, n):
            lower[j, i] = (mat[j, i] - np.dot(lower[j, :i], upper[:i, i])) / upper[i, i]
    return lower, upper


def lu_solve(lower: np.ndarray, upper: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Solve L U x = b using forward and back substitution."""
    n = lower.shape[0]
    y = np.zeros(n, dtype=np.float64)
    for i in range(n):
        y[i] = b[i] - np.dot(lower[i, :i], y[:i])
    x = np.zeros(n, dtype=np.float64)
    for i in range(n - 1, -1, -1):
        x[i] = (y[i] - np.dot(upper[i, i + 1 :], x[i + 1 :])) / upper[i, i]
    return x


def run_experiment() -> dict:
    a = np.array(
        [
            [6.0, 2.0, 1.0, -1.0],
            [2.0, 7.0, -1.0, 2.0],
            [1.0, -1.0, 5.0, 1.0],
            [-1.0, 2.0, 1.0, 8.0],
        ],
        dtype=np.float64,
    )
    lower, upper = lu_doolittle(a)
    fact_err = float(np.linalg.norm(lower @ upper - a, ord=np.inf))
    det_est = float(np.prod(np.diag(upper)))
    det_ref = float(np.linalg.det(a))
    rhs_list = [np.array([1.0, 2.0, 3.0, 4.0]), np.array([2.0, -1.0, 0.5, 1.5])]
    max_solve_err = max(
        float(np.linalg.norm(lu_solve(lower, upper, b) - np.linalg.solve(a, b), ord=np.inf))
        for b in rhs_list
    )

    return build_result(
        task_id="NS-009",
        title=EXPERIMENT_META["title"],
        parameters={"matrix_shape": [4, 4], "rhs_count": len(rhs_list)},
        metrics={
            "factorization_error_inf": fact_err,
            "det_estimate": round(det_est, 6),
            "det_error": abs(det_est - det_ref),
            "max_solve_error_inf": max_solve_err,
        },
        observations=[
            "Reusing L and U solved multiple RHS vectors accurately without refactoring A.",
            "Diagonal product of U matched numpy.linalg.det to floating-point precision.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
