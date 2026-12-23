"""Classic Rosenblatt Perceptron with geometric separating margin measurement."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "ML-018",
    "title": "Perceptron & Separating Margin",
    "category": "ml_engineering",
    "problem_statement": (
        "Learn a linear separating hyperplane on binary data using mistake-driven updates "
        "and measure the resulting geometric margin to the closest training point."
    ),
    "explanation": (
        "Converts binary labels to {-1, +1} and updates w += y_i * x_i, b += y_i on each "
        "misclassified point. Tracks updates per epoch and reports geometric margin "
        "min_i y_i * (w . x_i + b) / ||w|| once converged."
    ),
    "time_complexity": "O(epochs * n * d)",
    "space_complexity": "O(d) weight vector",
    "applications": [
        "Linearly separability smoke test on feature spaces",
        "Online mistake-driven binary classification",
        "Illustrating Novikoff's convergence theorem",
    ],
    "limitations": [
        "Does not converge on non-linearly separable data without averaging or margin loss.",
        "Stops at the first separating hyperplane rather than maximizing margin like SVM.",
    ],
    "example_input": "120 linearly separable 2D samples with clean margin gap",
    "example_output": "Zero training errors and strictly positive geometric margin",
}


class PerceptronNP:
    def __init__(self, max_epochs: int = 50, seed: int = 0) -> None:
        self.max_epochs = max_epochs
        self.seed = seed
        self.w_: np.ndarray | None = None
        self.b_: float = 0.0
        self.total_updates_: int = 0
        self.converged_: bool = False

    def fit(self, X: np.ndarray, y: np.ndarray) -> PerceptronNP:
        arr = np.asarray(X, dtype=float)
        ys = np.where(np.asarray(y, dtype=int) == 1, 1.0, -1.0)
        rng = np.random.default_rng(self.seed)
        w = np.zeros(arr.shape[1], dtype=float)
        b = 0.0
        updates = 0
        converged = False
        for _ in range(self.max_epochs):
            err_count = 0
            for idx in rng.permutation(len(arr)):
                if ys[idx] * (float(arr[idx] @ w) + b) <= 0.0:
                    w += ys[idx] * arr[idx]
                    b += float(ys[idx])
                    updates += 1
                    err_count += 1
            if err_count == 0:
                converged = True
                break
        self.w_ = w
        self.b_ = b
        self.total_updates_ = updates
        self.converged_ = converged
        return self

    def geometric_margin(self, X: np.ndarray, y: np.ndarray) -> float:
        assert self.w_ is not None
        norm = float(np.linalg.norm(self.w_))
        if norm == 0.0:
            return 0.0
        ys = np.where(np.asarray(y, dtype=int) == 1, 1.0, -1.0)
        margins = ys * (np.asarray(X, dtype=float) @ self.w_ + self.b_) / norm
        return float(np.min(margins))

    def predict(self, X: np.ndarray) -> np.ndarray:
        assert self.w_ is not None
        return ((np.asarray(X, dtype=float) @ self.w_ + self.b_) >= 0.0).astype(int)


def run_experiment() -> dict:
    rng = np.random.default_rng(18)
    c0 = rng.normal([-2.0, -2.0], 0.55, size=(60, 2))
    c1 = rng.normal([2.0, 2.0], 0.55, size=(60, 2))
    X = np.vstack([c0, c1])
    y = np.array([0] * 60 + [1] * 60)
    clf = PerceptronNP(max_epochs=50, seed=18).fit(X, y)
    margin = clf.geometric_margin(X, y)
    acc = float(np.mean(clf.predict(X) == y))
    return build_result(
        task_id="ML-018",
        title=str(EXPERIMENT_META["title"]),
        parameters={"samples": len(X), "max_epochs": 50},
        metrics={
            "converged": clf.converged_,
            "total_updates": clf.total_updates_,
            "accuracy": round(acc, 4),
            "geometric_margin": round(margin, 4),
        },
        observations=[
            f"Converged in {clf.total_updates_} mistake-driven updates with margin={margin:.4f}.",
            "Positive geometric margin confirms strict linear separability.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
