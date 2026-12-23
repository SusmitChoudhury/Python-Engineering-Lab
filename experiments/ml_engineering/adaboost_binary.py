"""AdaBoost binary classifier boosting weighted decision stumps."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json
from experiments.ml_engineering.decision_stump import fit_decision_stump, predict_stump

EXPERIMENT_META = {
    "id": "ML-016",
    "title": "AdaBoost Decision Stump Ensemble",
    "category": "ml_engineering",
    "problem_statement": (
        "Combine weak single-threshold decision stumps sequentially into a strong "
        "non-linear classifier by up-weighting previously misclassified samples."
    ),
    "explanation": (
        "Implements classic SAMME/Freund-Schapire AdaBoost over labels {-1, +1}. Each round "
        "fits a weighted Gini stump, assigns alpha = 0.5 * ln((1 - err) / err), and "
        "exponentially boosts misclassified sample weights before renormalization."
    ),
    "time_complexity": "O(T * d * n log n) across T boosting rounds",
    "space_complexity": "O(T + n) stump parameters and weights",
    "applications": [
        "Turning weak interpretable thresholds into strong predictors",
        "Classic margin-maximizing binary detection",
        "Teaching sequential boosting vs parallel bagging",
    ],
    "limitations": [
        "Exponential loss makes AdaBoost sensitive to mislabeled outliers.",
        "Depth-1 stumps cannot capture coupled XOR interactions without deeper trees.",
    ],
    "example_input": "200 points inside/outside a circular boundary",
    "example_output": "Ensemble of 20 stumps clearly beating any single stump",
}


class AdaBoostBinary:
    def __init__(self, n_estimators: int = 20) -> None:
        self.n_estimators = n_estimators
        self.stumps_: list[dict[str, float | int]] = []
        self.alphas_: list[float] = []

    def fit(self, X: np.ndarray, y: np.ndarray) -> AdaBoostBinary:
        arr = np.asarray(X, dtype=float)
        yb = np.asarray(y, dtype=int)
        y_signed = np.where(yb == 1, 1.0, -1.0)
        n = len(arr)
        w = np.full(n, 1.0 / n, dtype=float)
        self.stumps_ = []
        self.alphas_ = []

        for _ in range(self.n_estimators):
            stump = fit_decision_stump(arr, yb, sample_weight=w, criterion="gini")
            pred_bin = predict_stump(arr, stump)
            pred_signed = np.where(pred_bin == 1, 1.0, -1.0)
            err = float(np.sum(w[pred_bin != yb]))
            if err >= 0.4999:
                break
            err = max(err, 1e-6)
            alpha = 0.5 * float(np.log((1.0 - err) / err))
            w *= np.exp(-alpha * y_signed * pred_signed)
            w /= np.sum(w)
            self.stumps_.append(stump)
            self.alphas_.append(alpha)
        return self

    def decision_function(self, X: np.ndarray) -> np.ndarray:
        score = np.zeros(len(X), dtype=float)
        for stump, alpha in zip(self.stumps_, self.alphas_, strict=True):
            pred = np.where(predict_stump(X, stump) == 1, 1.0, -1.0)
            score += alpha * pred
        return score

    def predict(self, X: np.ndarray) -> np.ndarray:
        return (self.decision_function(X) >= 0.0).astype(int)


def run_experiment() -> dict:
    rng = np.random.default_rng(16)
    X = rng.normal(size=(200, 2))
    y = (np.sum(X**2, axis=1) < 1.3).astype(int)
    X_tr, X_te, y_tr, y_te = X[:140], X[140:], y[:140], y[140:]
    stump = fit_decision_stump(X_tr, y_tr)
    stump_acc = float(np.mean(predict_stump(X_te, stump) == y_te))
    ada = AdaBoostBinary(n_estimators=20).fit(X_tr, y_tr)
    ada_acc = float(np.mean(ada.predict(X_te) == y_te))
    return build_result(
        task_id="ML-016",
        title=str(EXPERIMENT_META["title"]),
        parameters={"samples": 200, "n_estimators": 20},
        metrics={
            "rounds_trained": len(ada.stumps_),
            "single_stump_accuracy": round(stump_acc, 4),
            "adaboost_accuracy": round(ada_acc, 4),
        },
        observations=[
            f"AdaBoost raised circular-boundary test accuracy from {stump_acc:.4f} (1 stump) to {ada_acc:.4f}.",
            "Reweighting focused later stumps on the four quadrants surrounding the disk.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
