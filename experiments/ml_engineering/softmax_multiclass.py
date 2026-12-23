"""Multiclass softmax (multinomial logistic) regression in pure NumPy."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "ML-019",
    "title": "Multiclass Softmax Logistic Regression",
    "category": "ml_engineering",
    "problem_statement": (
        "Classify samples across K >= 3 mutually exclusive classes with calibrated "
        "probability distributions using L2-regularized cross-entropy minimization."
    ),
    "explanation": (
        "Uses row-wise max-shifted softmax for overflow-free exponentiation and exact "
        "batch gradient descent over one-hot targets: dL/dW = X^T (P - Y) / n + l2 * W."
    ),
    "time_complexity": "O(epochs * n * d * K)",
    "space_complexity": "O(d * K + n * K)",
    "applications": [
        "Multi-class intent, category, and routing classification",
        "Calibrated linear baseline before deep softmax heads",
        "Log-linear probability estimation across discrete labels",
    ],
    "limitations": [
        "Linear decision boundaries cannot separate nested or curved class manifolds.",
        "Assumes classes are mutually exclusive rather than multi-label.",
    ],
    "example_input": "240 synthetic 3-class 2D samples split 180/60",
    "example_output": "Holdout accuracy > 0.90 with class probabilities summing to 1.0",
}


def _softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - np.max(logits, axis=1, keepdims=True)
    exps = np.exp(shifted)
    return np.asarray(exps / np.sum(exps, axis=1, keepdims=True), dtype=float)


class SoftmaxRegressionNP:
    def __init__(self, lr: float = 0.2, epochs: int = 350, l2: float = 1e-2) -> None:
        self.lr = lr
        self.epochs = epochs
        self.l2 = l2
        self.W_: np.ndarray | None = None
        self.b_: np.ndarray | None = None
        self.classes_: np.ndarray | None = None

    def fit(self, X: np.ndarray, y: np.ndarray) -> SoftmaxRegressionNP:
        arr = np.asarray(X, dtype=float)
        labels = np.asarray(y)
        self.classes_ = np.unique(labels)
        k = len(self.classes_)
        n, d = arr.shape
        y_idx = np.searchsorted(self.classes_, labels)
        y_oh = np.eye(k, dtype=float)[y_idx]
        w = np.zeros((d, k), dtype=float)
        b = np.zeros(k, dtype=float)
        for _ in range(self.epochs):
            probs = _softmax(arr @ w + b)
            diff = probs - y_oh
            w -= self.lr * ((arr.T @ diff) / n + self.l2 * w)
            b -= self.lr * np.mean(diff, axis=0)
        self.W_ = w
        self.b_ = b
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        assert self.W_ is not None and self.b_ is not None
        return _softmax(np.asarray(X, dtype=float) @ self.W_ + self.b_)

    def predict(self, X: np.ndarray) -> np.ndarray:
        assert self.classes_ is not None
        return np.asarray(self.classes_[np.argmax(self.predict_proba(X), axis=1)])


def run_experiment() -> dict:
    rng = np.random.default_rng(19)
    centers = [[-2.0, -1.0], [2.0, -1.0], [0.0, 2.2]]
    xs = [rng.normal(c, 0.75, size=(80, 2)) for c in centers]
    X = np.vstack(xs)
    y = np.array([0] * 80 + [1] * 80 + [2] * 80)
    perm = rng.permutation(len(X))
    X, y = X[perm], y[perm]
    clf = SoftmaxRegressionNP(lr=0.2, epochs=350, l2=1e-2).fit(X[:180], y[:180])
    probs = clf.predict_proba(X[180:])
    acc = float(np.mean(clf.predict(X[180:]) == y[180:]))
    row_sum_err = float(np.max(np.abs(probs.sum(axis=1) - 1.0)))
    return build_result(
        task_id="ML-019",
        title=str(EXPERIMENT_META["title"]),
        parameters={"samples": 240, "classes": 3, "epochs": 350},
        metrics={
            "test_accuracy": round(acc, 4),
            "max_prob_sum_error": round(row_sum_err, 12),
        },
        observations=[
            f"Softmax regression achieved {acc:.4f} holdout accuracy across 3 Gaussian clusters.",
            "Max-shifted logits guaranteed numerically exact simplex probabilities.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
