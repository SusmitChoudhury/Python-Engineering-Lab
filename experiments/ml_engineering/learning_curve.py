"""Bias-variance learning curve analyzer evaluating train vs validation error."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "ML-025",
    "title": "Learning Curve Sample-Size Analyzer",
    "category": "ml_engineering",
    "problem_statement": (
        "Diagnose high bias vs high variance by measuring ridge regression training and "
        "validation MSE across progressively larger training set sizes."
    ),
    "explanation": (
        "Holds out a fixed validation split, fits closed-form ridge regression on nested "
        "prefixes of increasing fractions of the training set, and tracks the narrowing "
        "generalization gap between train MSE and validation MSE."
    ),
    "time_complexity": "O(S * n * d^2 + S * d^3) for S sample sizes",
    "space_complexity": "O(n * d + S)",
    "applications": [
        "Deciding whether collecting more training rows will improve performance",
        "Diagnosing underfitting vs overfitting regimes",
        "Model capacity planning before hyperparameter tuning",
    ],
    "limitations": [
        "Single train/val split introduces variance at very small sample sizes.",
        "Assumes i.i.d. shuffled training prefix ordering.",
    ],
    "example_input": "220 synthetic 6-feature regression samples across 6 train fractions",
    "example_output": "Validation MSE decreases and train-val gap narrows with more data",
}


def compute_learning_curve(
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_val: np.ndarray,
    y_val: np.ndarray,
    sizes: list[int],
    alpha: float = 0.5,
) -> list[dict[str, float | int]]:
    """Compute train and validation MSE across requested training subset sizes."""
    curve: list[dict[str, float | int]] = []
    d = X_train.shape[1]
    reg = alpha * np.eye(d + 1)
    reg[0, 0] = 0.0
    xv_aug = np.column_stack([np.ones(len(X_val)), X_val])

    for n in sizes:
        xs = np.column_stack([np.ones(n), X_train[:n]])
        ys = y_train[:n]
        w = np.linalg.solve(xs.T @ xs + reg, xs.T @ ys)
        tr_mse = float(np.mean((xs @ w - ys) ** 2))
        va_mse = float(np.mean((xv_aug @ w - y_val) ** 2))
        curve.append(
            {
                "train_size": n,
                "train_mse": round(tr_mse, 4),
                "val_mse": round(va_mse, 4),
                "gap": round(va_mse - tr_mse, 4),
            }
        )
    return curve


def run_experiment() -> dict:
    rng = np.random.default_rng(25)
    X = rng.normal(size=(220, 6))
    true_w = np.array([2.0, -1.5, 1.0, 0.7, -0.8, 1.2])
    y = 3.0 + X @ true_w + rng.normal(scale=0.5, size=220)
    X_tr, X_va, y_tr, y_va = X[:160], X[160:], y[:160], y[160:]
    sizes = [12, 20, 35, 60, 100, 160]
    curve = compute_learning_curve(X_tr, y_tr, X_va, y_va, sizes, alpha=0.2)
    return build_result(
        task_id="ML-025",
        title=str(EXPERIMENT_META["title"]),
        parameters={"total_samples": 220, "val_samples": 60, "sizes": sizes},
        metrics={
            "curve": curve,
            "initial_val_mse": curve[0]["val_mse"],
            "final_val_mse": curve[-1]["val_mse"],
            "gap_shrank": float(curve[-1]["gap"]) < float(curve[0]["gap"]),
        },
        observations=[
            f"Validation MSE improved from {curve[0]['val_mse']} (n=12) to {curve[-1]['val_mse']} (n=160).",
            "Train-validation gap collapsed steadily as sample count exceeded feature dimension.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
