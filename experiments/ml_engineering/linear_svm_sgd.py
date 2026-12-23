"""Hinge-loss L2-regularized linear SVM trained via stochastic gradient descent."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "ML-020",
    "title": "Linear SVM via Hinge-Loss SGD",
    "category": "ml_engineering",
    "problem_statement": (
        "Maximize the soft separating margin between two classes by optimizing L2-regularized "
        "hinge loss max(0, 1 - y * (w . x + b)) using pure NumPy SGD."
    ),
    "explanation": (
        "Converts targets to {-1, +1} and minimizes lambda * ||w||^2 / 2 + mean(hinge) "
        "over shuffled epochs with decaying step size. Violating points push w toward "
        "y * x while every step applies weight decay shrinkage."
    ),
    "time_complexity": "O(epochs * n * d)",
    "space_complexity": "O(d) primal weight vector",
    "applications": [
        "Fast large-margin linear classification",
        "High-dimensional sparse text and TF-IDF pipelines",
        "Comparing margin loss vs logistic cross-entropy",
    ],
    "limitations": [
        "Primal linear SVM cannot model non-linear boundaries without explicit feature maps.",
        "Raw hinge scores are uncalibrated margins rather than probabilities.",
    ],
    "example_input": "200 standardized binary samples with mild Gaussian overlap",
    "example_output": "High holdout accuracy and positive average margin",
}


class LinearSVMSGD:
    def __init__(self, l2: float = 0.05, lr: float = 0.08, epochs: int = 40, seed: int = 0) -> None:
        self.l2 = l2
        self.lr = lr
        self.epochs = epochs
        self.seed = seed
        self.w_: np.ndarray | None = None
        self.b_: float = 0.0

    def fit(self, X: np.ndarray, y: np.ndarray) -> LinearSVMSGD:
        arr = np.asarray(X, dtype=float)
        ys = np.where(np.asarray(y, dtype=int) == 1, 1.0, -1.0)
        rng = np.random.default_rng(self.seed)
        w = np.zeros(arr.shape[1], dtype=float)
        b = 0.0
        for epoch in range(1, self.epochs + 1):
            step = self.lr / (1.0 + 0.05 * epoch)
            for idx in rng.permutation(len(arr)):
                xi = arr[idx]
                yi = ys[idx]
                if yi * (float(xi @ w) + b) < 1.0:
                    w -= step * (self.l2 * w - yi * xi)
                    b += step * float(yi)
                else:
                    w -= step * (self.l2 * w)
        self.w_ = w
        self.b_ = b
        return self

    def decision_function(self, X: np.ndarray) -> np.ndarray:
        assert self.w_ is not None
        return np.asarray(np.asarray(X, dtype=float) @ self.w_ + self.b_, dtype=float)

    def predict(self, X: np.ndarray) -> np.ndarray:
        return (self.decision_function(X) >= 0.0).astype(int)

    def hinge_loss(self, X: np.ndarray, y: np.ndarray) -> float:
        ys = np.where(np.asarray(y, dtype=int) == 1, 1.0, -1.0)
        return float(np.mean(np.maximum(0.0, 1.0 - ys * self.decision_function(X))))


def run_experiment() -> dict:
    rng = np.random.default_rng(20)
    c0 = rng.normal([-1.5, -1.2, 0.3], 0.85, size=(100, 3))
    c1 = rng.normal([1.5, 1.2, -0.3], 0.85, size=(100, 3))
    X = np.vstack([c0, c1])
    y = np.array([0] * 100 + [1] * 100)
    perm = rng.permutation(len(X))
    X, y = X[perm], y[perm]
    svm = LinearSVMSGD(l2=0.05, lr=0.08, epochs=40, seed=20).fit(X[:150], y[:150])
    test_acc = float(np.mean(svm.predict(X[150:]) == y[150:]))
    test_hinge = svm.hinge_loss(X[150:], y[150:])
    assert svm.w_ is not None
    return build_result(
        task_id="ML-020",
        title=str(EXPERIMENT_META["title"]),
        parameters={"samples": 200, "l2": 0.05, "epochs": 40},
        metrics={
            "test_accuracy": round(test_acc, 4),
            "test_hinge_loss": round(test_hinge, 4),
            "weight_norm": round(float(np.linalg.norm(svm.w_)), 4),
        },
        observations=[
            f"Primal hinge-loss SGD achieved {test_acc:.4f} holdout accuracy (hinge={test_hinge:.4f}).",
            "Decaying step size stabilized margin updates on overlapping Gaussian clusters.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
