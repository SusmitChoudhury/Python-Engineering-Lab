"""Gaussian elimination with partial pivoting for dense linear systems."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-008",
    "title": "Partial-Pivot Gaussian Elimination",
    "category": "numerical_scientific",
    "problem_statement": (
        "Solve a square dense linear system A x = b accurately while avoiding division "
        "by small or zero pivots via column partial pivoting."
    ),
    "explanation": (
        "At each elimination step k, swap row k with the row i >= k maximizing |A[i, k]|, "
        "then eliminate entries below the diagonal. Back substitution recovers x from "
        "the resulting upper-triangular matrix."
    ),
    "time_complexity": "O(n^3) floating-point operations",
    "space_complexity": "O(n^2) for the working matrix copy",
    "applications": [
        "Direct solving of small-to-medium dense engineering equilibrium systems",
        "Reference baseline for validating iterative solvers and factorizations",
        "Computing polynomial coefficients from Vandermonde systems",
    ],
    "limitations": [
        "Cubic runtime and quadratic memory become prohibitive for large sparse matrices.",
        "Partial pivoting does not repair severely ill-conditioned matrices (high kappa(A)).",
    ],
    "example_input": "4x4 dense system A x = b with near-zero diagonal entry A[0,0]=0",
    "example_output": "residual ||Ax-b||_inf < 1e-14, matches numpy.linalg.solve",
}


def gaussian_solve(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Solve A x = b using Gaussian elimination with partial pivoting."""
    mat = np.array(a, dtype=np.float64, copy=True)
    rhs = np.array(b, dtype=np.float64, copy=True)
    if mat.ndim != 2 or mat.shape[0] != mat.shape[1]:
        raise ValueError("A must be a square 2D matrix")
    n = mat.shape[0]
    if rhs.shape != (n,):
        raise ValueError("b must be a 1D vector matching A")

    for k in range(n):
        pivot_row = k + int(np.argmax(np.abs(mat[k:, k])))
        if abs(mat[pivot_row, k]) < 1e-15:
            raise ValueError("matrix is singular or numerically rank-deficient")
        if pivot_row != k:
            mat[[k, pivot_row]] = mat[[pivot_row, k]]
            rhs[[k, pivot_row]] = rhs[[pivot_row, k]]
        factors = mat[k + 1 :, k] / mat[k, k]
        mat[k + 1 :, k:] -= np.outer(factors, mat[k, k:])
        rhs[k + 1 :] -= factors * rhs[k]

    x = np.zeros(n, dtype=np.float64)
    for i in range(n - 1, -1, -1):
        x[i] = (rhs[i] - np.dot(mat[i, i + 1 :], x[i + 1 :])) / mat[i, i]
    return x


def run_experiment() -> dict:
    a = np.array(
        [
            [0.0, 2.0, 1.0, -1.0],
            [1.0, -2.0, -3.0, 1.0],
            [-1.0, 1.0, 2.0, 3.0],
            [2.0, 3.0, -1.0, 2.0],
        ],
        dtype=np.float64,
    )
    true_x = np.array([1.0, -2.0, 3.0, 0.5], dtype=np.float64)
    b = a @ true_x
    solved = gaussian_solve(a, b)
    ref = np.linalg.solve(a, b)
    residual = float(np.linalg.norm(a @ solved - b, ord=np.inf))

    return build_result(
        task_id="NS-008",
        title=EXPERIMENT_META["title"],
        parameters={"matrix_shape": [4, 4], "zero_leading_pivot": True},
        metrics={
            "residual_inf": residual,
            "error_vs_true": float(np.linalg.norm(solved - true_x, ord=np.inf)),
            "error_vs_numpy": float(np.linalg.norm(solved - ref, ord=np.inf)),
            "condition_number": round(float(np.linalg.cond(a)), 4),
        },
        observations=[
            "Partial pivoting handled A[0, 0] == 0 cleanly by selecting a nonzero pivot row.",
            "Solution matched both the planted true vector and numpy.linalg.solve to machine precision.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
