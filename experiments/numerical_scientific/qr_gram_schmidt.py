"""Modified Gram-Schmidt QR decomposition and least-squares solving."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-011",
    "title": "Modified Gram-Schmidt QR Decomposition",
    "category": "numerical_scientific",
    "problem_statement": (
        "Decompose a full-column-rank matrix A into orthonormal Q and upper-triangular R "
        "with improved orthogonality stability over classical Gram-Schmidt."
    ),
    "explanation": (
        "Modified Gram-Schmidt subtracts each column's projection onto the newly normalized "
        "basis vector immediately from all remaining columns. Compared with classical GS, "
        "it markedly reduces loss of orthogonality on moderately ill-conditioned matrices."
    ),
    "time_complexity": "O(m * n^2) for an m x n matrix",
    "space_complexity": "O(m * n + n^2) for thin Q and R",
    "applications": [
        "Solving overdetermined linear least-squares problems without squaring kappa(A)",
        "Basis construction inside Arnoldi and GMRES Krylov solvers",
        "QR eigenvalue iteration building block",
    ],
    "limitations": [
        "Householder reflections retain tighter orthogonality when kappa(A) is extreme.",
        "Assumes linearly independent columns; zero residual norms raise ValueError.",
    ],
    "example_input": "6x3 tall matrix A (rank 3)",
    "example_output": "||QR - A||_inf < 1e-14, ||Q^T Q - I||_inf < 1e-14",
}


def qr_modified_gs(a: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Compute thin QR factorization A = Q @ R via modified Gram-Schmidt."""
    mat = np.asarray(a, dtype=np.float64)
    if mat.ndim != 2:
        raise ValueError("A must be a 2D matrix")
    m, n = mat.shape
    if m < n:
        raise ValueError("thin QR requires rows >= columns")
    work = mat.copy()
    q = np.zeros((m, n), dtype=np.float64)
    r = np.zeros((n, n), dtype=np.float64)
    for j in range(n):
        norm = float(np.linalg.norm(work[:, j]))
        if norm < 1e-15:
            raise ValueError("columns of A are linearly dependent")
        r[j, j] = norm
        q[:, j] = work[:, j] / norm
        for k in range(j + 1, n):
            r[j, k] = float(np.dot(q[:, j], work[:, k]))
            work[:, k] -= r[j, k] * q[:, j]
    return q, r


def qr_least_squares(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Solve min ||A x - b||_2 using thin QR decomposition."""
    q, r = qr_modified_gs(a)
    rhs = q.T @ b
    n = r.shape[0]
    x = np.zeros(n, dtype=np.float64)
    for i in range(n - 1, -1, -1):
        x[i] = (rhs[i] - np.dot(r[i, i + 1 :], x[i + 1 :])) / r[i, i]
    return x


def run_experiment() -> dict:
    xs = np.linspace(0.0, 2.0, 6)
    a = np.column_stack([np.ones_like(xs), xs, xs * xs])
    b = 1.5 - 0.8 * xs + 2.2 * xs * xs
    q, r = qr_modified_gs(a)
    coef = qr_least_squares(a, b)
    ref_coef = np.linalg.lstsq(a, b, rcond=None)[0]

    return build_result(
        task_id="NS-011",
        title=EXPERIMENT_META["title"],
        parameters={"matrix_shape": [6, 3], "basis": "quadratic_vandermonde"},
        metrics={
            "reconstruction_error_inf": float(np.linalg.norm(q @ r - a, ord=np.inf)),
            "orthogonality_error_inf": float(
                np.linalg.norm(q.T @ q - np.eye(3), ord=np.inf)
            ),
            "coef_error_vs_lstsq": float(np.linalg.norm(coef - ref_coef, ord=np.inf)),
            "fitted_coefficients": [round(float(c), 6) for c in coef],
        },
        observations=[
            "Modified Gram-Schmidt kept Q^T Q within machine precision of the identity.",
            "Recovered the planted quadratic regression coefficients without forming A^T A.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
