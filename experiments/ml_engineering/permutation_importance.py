"""Model-agnostic permutation feature importance via column shuffling."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "ML-028",
    "title": "Permutation Feature Importance",
    "category": "ml_engineering",
    "problem_statement": (
        "Rank input feature contributions for any trained estimator by measuring the "
        "drop in validation score when each feature column is randomly shuffled."
    ),
    "explanation": (
        "Evaluates baseline validation score (such as negative MSE or accuracy), then "
        "repeats random column permutations R times per feature on a copy of X_val to "
        "compute mean and standard deviation of score degradation."
    ),
    "time_complexity": "O(d * R * cost_predict(m, d))",
    "space_complexity": "O(m * d) validation matrix copy",
    "applications": [
        "Model-agnostic explainability on holdout sets",
        "Identifying redundant or noisy features for pruning",
        "Auditing whether models rely on spurious columns",
    ],
    "limitations": [
        "Correlated features split importance and yield unrealistic shuffled combinations.",
        "Should be measured on held-out validation data rather than training data.",
    ],
    "example_input": "Linear model over 2 strong signals, 1 weak signal, and 2 noise features",
    "example_output": "Exact importance ranking putting true signal features first",
}


def permutation_importance(
    predict_fn: Callable[[np.ndarray], np.ndarray],
    score_fn: Callable[[np.ndarray, np.ndarray], float],
    X: np.ndarray,
    y: np.ndarray,
    n_repeats: int = 10,
    seed: int = 0,
) -> list[dict[str, float | int]]:
    """Compute mean and std score drop when each column of X is shuffled."""
    arr = np.asarray(X, dtype=float)
    yt = np.asarray(y, dtype=float)
    baseline = float(score_fn(yt, predict_fn(arr)))
    rng = np.random.default_rng(seed)
    work = arr.copy()
    importances: list[dict[str, float | int]] = []

    for col in range(arr.shape[1]):
        orig = arr[:, col].copy()
        drops = np.empty(n_repeats, dtype=float)
        for rep in range(n_repeats):
            work[:, col] = rng.permutation(orig)
            drops[rep] = baseline - float(score_fn(yt, predict_fn(work)))
        work[:, col] = orig
        importances.append(
            {
                "feature": col,
                "importance_mean": round(float(np.mean(drops)), 4),
                "importance_std": round(float(np.std(drops)), 4),
            }
        )
    importances.sort(key=lambda item: float(item["importance_mean"]), reverse=True)
    return importances


def run_experiment() -> dict:
    rng = np.random.default_rng(28)
    X = rng.normal(size=(200, 5))
    true_w = np.array([3.5, 0.0, -2.0, 0.6, 0.0])
    y = X @ true_w + rng.normal(scale=0.3, size=200)
    X_tr, X_va, y_tr, y_va = X[:140], X[140:], y[:140], y[140:]
    w_hat, *_ = np.linalg.lstsq(X_tr, y_tr, rcond=None)
    ranked = permutation_importance(
        predict_fn=lambda mat: mat @ w_hat,
        score_fn=lambda yt, yp: -float(np.mean((yt - yp) ** 2)),
        X=X_va,
        y=y_va,
        n_repeats=15,
        seed=28,
    )
    return build_result(
        task_id="ML-028",
        title=str(EXPERIMENT_META["title"]),
        parameters={"samples": 200, "features": 5, "n_repeats": 15},
        metrics={
            "ranking": ranked,
            "top_two_features": [ranked[0]["feature"], ranked[1]["feature"]],
        },
        observations=[
            f"Recovered strongest signals first (features {ranked[0]['feature']} and {ranked[1]['feature']}).",
            "Pure noise features clustered near zero MSE degradation.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
