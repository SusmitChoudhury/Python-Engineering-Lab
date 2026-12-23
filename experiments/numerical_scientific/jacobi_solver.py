"""Jacobi iterative linear solver for diagonally dominant systems."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-013",
    "title": "Jacobi Iterative Linear Solver",
    "category": "numerical_scientific",
    "problem_statement": (
        "Solve a diagonally dominant linear system A x = b iteratively by updating "
        "every coordinate simultaneously from the previous iterate."
    ),
    "explanation": (
        "Splitting A = D + R into diagonal D and remainder R yields the fixed-point "
        "update x^{(k+1)} = D^{-1} (b - R x^{(k)}). Strict diagonal dominance guarantees "
        "convergence, and all coordinates within a step can be computed in parallel."
    ),
    "time_complexity": "O(k * n^2) dense (or O(k * nnz) sparse) over k iterations",
    "space_complexity": "O(n) for iterate vectors",
    "applications": [
        "Parallelizable smoothing sweeps inside multigrid PDE solvers",
        "Distributed linear solves on sparse network equilibrium equations",
        "Warm-started linear updates when A or b shifts slightly",
    ],
    "limitations": [
        "May diverge if the matrix is not diagonally dominant or spectral radius >= 1.",
        "Converges more slowly than Gauss-Seidel, SOR, or conjugate gradient.",
    ],
    "example_input": "4x4 strictly diagonally dominant matrix, tol=1e-10",
    "example_output": "residual < 1e-10, matches numpy.linalg.solve",
}


def is_strictly_diagonally_dominant(a: np.ndarray) -> bool:
    diag = np.abs(np.diag(a))
    off = np.sum(np.abs(a), axis=1) - diag
    return bool(np.all(diag > off))


def jacobi_solve(
    a: np.ndarray,
    b: np.ndarray,
    tol: float = 1e-10,
    max_iter: int = 500,
) -> tuple[np.ndarray, int, float]:
    """Return (solution, iterations, residual_inf)."""
    mat = np.asarray(a, dtype=np.float64)
    rhs = np.asarray(b, dtype=np.float64)
    diag = np.diag(mat)
    if np.any(np.abs(diag) < 1e-15):
        raise ValueError("zero diagonal entry encountered in Jacobi solver")
    rem = mat - np.diagflat(diag)
    x = np.zeros_like(rhs)
    residual = float(np.linalg.norm(mat @ x - rhs, ord=np.inf))
    for step in range(1, max_iter + 1):
        x_next = (rhs - rem @ x) / diag
        residual = float(np.linalg.norm(mat @ x_next - rhs, ord=np.inf))
        x = x_next
        if residual <= tol:
            return x, step, residual
    return x, max_iter, residual


def run_experiment() -> dict:
    a = np.array(
        [
            [10.0, -1.0, 2.0, 0.0],
            [-1.0, 11.0, -1.0, 3.0],
            [2.0, -1.0, 10.0, -1.0],
            [0.0, 3.0, -1.0, 8.0],
        ],
        dtype=np.float64,
    )
    b = np.array([6.0, 25.0, -11.0, 15.0], dtype=np.float64)
    solved, iters, residual = jacobi_solve(a, b, tol=1e-10)
    ref = np.linalg.solve(a, b)

    return build_result(
        task_id="NS-013",
        title=EXPERIMENT_META["title"],
        parameters={"matrix_shape": [4, 4], "tol": 1e-10, "max_iter": 500},
        metrics={
            "strictly_diagonally_dominant": is_strictly_diagonally_dominant(a),
            "iterations": iters,
            "residual_inf": residual,
            "error_vs_numpy": float(np.linalg.norm(solved - ref, ord=np.inf)),
            "solution": [round(float(v), 8) for v in solved],
        },
        observations=[
            "Strict diagonal dominance ensured smooth linear convergence of Jacobi sweeps.",
            "Final iterate matched the direct numpy.linalg.solve solution to 1e-10.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
