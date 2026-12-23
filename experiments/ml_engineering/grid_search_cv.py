"""Deterministic K-Fold cross-validation grid search for hyperparameter tuning."""

from __future__ import annotations

from itertools import product
from typing import Any

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "ML-026",
    "title": "Deterministic K-Fold Grid Search CV",
    "category": "ml_engineering",
    "problem_statement": (
        "Select optimal regularization hyperparameters objectively by evaluating the "
        "Cartesian product of parameter candidates across deterministic K-Fold splits."
    ),
    "explanation": (
        "Shuffles indices once with a fixed seed, slices K disjoint validation folds, "
        "fits a standardized ridge regressor inside each fold to prevent scaling leakage, "
        "and ranks parameter sets by mean validation RMSE."
    ),
    "time_complexity": "O(|grid| * K * (n * d^2 + d^3))",
    "space_complexity": "O(n * d + |grid| * K)",
    "applications": [
        "Reproducible ridge/regularization hyperparameter tuning",
        "Automated model selection inside training pipelines",
        "Comparing sensitivity across log-spaced alpha grids",
    ],
    "limitations": [
        "Exhaustive grid search scales exponentially with hyperparameter count.",
        "Nested CV is needed for an unbiased estimate of the chosen winner's generalization error.",
    ],
    "example_input": "180 correlated regression rows searched over 6 ridge alpha values (5-fold)",
    "example_output": "Ranked CV table identifying optimal regularization strength",
}


def kfold_indices(n: int, k: int = 5, seed: int = 0) -> list[tuple[np.ndarray, np.ndarray]]:
    perm = np.random.default_rng(seed).permutation(n)
    folds = np.array_split(perm, k)
    splits: list[tuple[np.ndarray, np.ndarray]] = []
    for i in range(k):
        val = folds[i]
        train = np.concatenate([folds[j] for j in range(k) if j != i])
        splits.append((train, val))
    return splits


def grid_search_ridge_cv(
    X: np.ndarray,
    y: np.ndarray,
    param_grid: dict[str, list[Any]],
    k: int = 5,
    seed: int = 0,
) -> list[dict[str, Any]]:
    arr = np.asarray(X, dtype=float)
    target = np.asarray(y, dtype=float)
    splits = kfold_indices(len(arr), k=k, seed=seed)
    keys = list(param_grid.keys())
    leaderboard: list[dict[str, Any]] = []

    for values in product(*(param_grid[key] for key in keys)):
        params = dict(zip(keys, values, strict=True))
        alpha = float(params["alpha"])
        fold_rmses: list[float] = []
        for tr, va in splits:
            mu = arr[tr].mean(axis=0)
            sd = np.where(arr[tr].std(axis=0) == 0.0, 1.0, arr[tr].std(axis=0))
            xtr = (arr[tr] - mu) / sd
            xva = (arr[va] - mu) / sd
            y_mean = float(target[tr].mean())
            w = np.linalg.solve(xtr.T @ xtr + alpha * np.eye(xtr.shape[1]), xtr.T @ (target[tr] - y_mean))
            pred = xva @ w + y_mean
            fold_rmses.append(float(np.sqrt(np.mean((pred - target[va]) ** 2))))
        leaderboard.append(
            {
                "params": params,
                "mean_rmse": round(float(np.mean(fold_rmses)), 4),
                "std_rmse": round(float(np.std(fold_rmses)), 4),
            }
        )
    leaderboard.sort(key=lambda row: (row["mean_rmse"], row["std_rmse"]))
    return leaderboard


def run_experiment() -> dict:
    rng = np.random.default_rng(26)
    z = rng.normal(size=(180, 1))
    X = np.hstack([z + 0.1 * rng.normal(size=(180, 5)), rng.normal(size=(180, 5))])
    y = 2.0 + 3.0 * z[:, 0] + rng.normal(scale=0.6, size=180)
    board = grid_search_ridge_cv(X, y, {"alpha": [0.001, 0.05, 0.5, 5.0, 25.0, 100.0]}, k=5, seed=26)
    return build_result(
        task_id="ML-026",
        title=str(EXPERIMENT_META["title"]),
        parameters={"samples": 180, "folds": 5, "candidates": len(board)},
        metrics={
            "best_params": board[0]["params"],
            "best_rmse": board[0]["mean_rmse"],
            "worst_rmse": board[-1]["mean_rmse"],
            "leaderboard": board,
        },
        observations=[
            f"5-fold CV selected alpha={board[0]['params']['alpha']} with RMSE={board[0]['mean_rmse']}.",
            "Per-fold standardization eliminated scaling leakage across validation splits.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
