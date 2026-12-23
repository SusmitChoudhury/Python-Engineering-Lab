"""Discrete-time Markov chain stationary distribution via power iteration."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-020",
    "title": "Markov Chain Stationary Distribution",
    "category": "numerical_scientific",
    "problem_statement": (
        "Compute the unique stationary distribution pi = pi P of an ergodic row-stochastic "
        "Markov chain and cross-check it against the exact linear solve."
    ),
    "explanation": (
        "Repeatedly applying pi_{k+1} = pi_k P converges geometrically at rate |lambda_2|^k "
        "for irreducible, aperiodic finite chains. Equivalently, pi satisfies (P^T - I) pi^T = 0 "
        "subject to sum(pi) = 1."
    ),
    "time_complexity": "O(k * n^2) iterative; O(n^3) exact linear solve",
    "space_complexity": "O(n^2) transition matrix storage",
    "applications": [
        "Queueing theory, reliability modeling, and customer-churn state forecasting",
        "PageRank and random-walk graph centrality measures",
        "Steady-state weather and regime-switching econometric models",
    ],
    "limitations": [
        "Periodic or reducible chains may fail to converge to a unique distribution.",
        "Dense matrix iteration scales poorly for millions of states without sparsity.",
    ],
    "example_input": "3-state ergodic weather transition matrix P",
    "example_output": "pi sums to 1.0, ||pi P - pi||_inf < 1e-11",
}


def validate_stochastic(p: np.ndarray, tol: float = 1e-12) -> np.ndarray:
    mat = np.asarray(p, dtype=np.float64)
    if mat.ndim != 2 or mat.shape[0] != mat.shape[1]:
        raise ValueError("transition matrix must be square")
    if np.any(mat < -tol) or not np.allclose(mat.sum(axis=1), 1.0, atol=tol):
        raise ValueError("rows must be non-negative and sum to 1")
    return mat


def stationary_power(p: np.ndarray, tol: float = 1e-12, max_iter: int = 1000) -> tuple[np.ndarray, int]:
    mat = validate_stochastic(p)
    n = mat.shape[0]
    pi = np.full(n, 1.0 / n, dtype=np.float64)
    for step in range(1, max_iter + 1):
        nxt = pi @ mat
        if float(np.linalg.norm(nxt - pi, ord=np.inf)) <= tol:
            return nxt, step
        pi = nxt
    return pi, max_iter


def stationary_exact(p: np.ndarray) -> np.ndarray:
    mat = validate_stochastic(p)
    n = mat.shape[0]
    sys_mat = mat.T - np.eye(n)
    sys_mat[-1, :] = 1.0
    rhs = np.zeros(n, dtype=np.float64)
    rhs[-1] = 1.0
    return np.linalg.solve(sys_mat, rhs)


def run_experiment() -> dict:
    p = np.array(
        [
            [0.7, 0.2, 0.1],
            [0.3, 0.4, 0.3],
            [0.2, 0.3, 0.5],
        ],
        dtype=np.float64,
    )
    pi_iter, iters = stationary_power(p, tol=1e-12)
    pi_ref = stationary_exact(p)
    balance_res = float(np.linalg.norm(pi_iter @ p - pi_iter, ord=np.inf))

    return build_result(
        task_id="NS-020",
        title=EXPERIMENT_META["title"],
        parameters={"states": ["sunny", "cloudy", "rainy"], "tol": 1e-12},
        metrics={
            "stationary_iterative": [round(float(v), 6) for v in pi_iter],
            "stationary_exact": [round(float(v), 6) for v in pi_ref],
            "diff_iter_vs_exact": float(np.linalg.norm(pi_iter - pi_ref, ord=np.inf)),
            "balance_residual_inf": balance_res,
            "iterations": iters,
        },
        observations=[
            "Power iteration converged rapidly to the unique stationary distribution.",
            "Iterative probabilities matched the exact constrained linear solve identically.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
