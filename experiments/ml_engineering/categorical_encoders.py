"""Leak-free One-Hot and smoothed Target categorical encoders in pure NumPy."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "ML-006",
    "title": "Categorical One-Hot & Target Encoders",
    "category": "ml_engineering",
    "problem_statement": (
        "Encode discrete string categories into numeric feature arrays while preventing "
        "target leakage and handling unseen test-time categories gracefully."
    ),
    "explanation": (
        "OneHotEncoderNP builds a sorted vocabulary from training values only and maps "
        "unseen categories to all-zero rows. TargetEncoderNP applies Bayesian m-estimate "
        "smoothing (count * mean + m * global_mean) / (count + m) fitted strictly on train."
    ),
    "time_complexity": "O(n * k) fitting and transforming k categories",
    "space_complexity": "O(n * k) for one-hot matrix; O(n + k) for target encoding",
    "applications": [
        "Tabular feature pipelines for linear and tree models",
        "High-cardinality categorical encoding without dimension blow-up",
        "Production scoring resilient to newly introduced categories",
    ],
    "limitations": [
        "In-fold target encoding still requires out-of-fold CV splits to avoid overfitting train targets.",
        "One-hot encoding creates sparse wide matrices for very high cardinality columns.",
    ],
    "example_input": "120 categorical region/tier records split 80/40 with unseen test category",
    "example_output": "Binary one-hot matrix and smoothed probability encodings",
}


class OneHotEncoderNP:
    def __init__(self) -> None:
        self.categories_: list[str] = []
        self._index: dict[str, int] = {}

    def fit(self, values: list[str]) -> OneHotEncoderNP:
        self.categories_ = sorted(set(values))
        self._index = {cat: idx for idx, cat in enumerate(self.categories_)}
        return self

    def transform(self, values: list[str]) -> np.ndarray:
        out = np.zeros((len(values), len(self.categories_)), dtype=float)
        for row, val in enumerate(values):
            idx = self._index.get(val)
            if idx is not None:
                out[row, idx] = 1.0
        return out

    def fit_transform(self, values: list[str]) -> np.ndarray:
        return self.fit(values).transform(values)


class TargetEncoderNP:
    def __init__(self, smoothing: float = 10.0) -> None:
        self.smoothing = smoothing
        self.global_mean_: float = 0.0
        self.mapping_: dict[str, float] = {}

    def fit(self, values: list[str], y: np.ndarray) -> TargetEncoderNP:
        y_arr = np.asarray(y, dtype=float)
        self.global_mean_ = float(np.mean(y_arr))
        buckets: dict[str, list[float]] = {}
        for val, target in zip(values, y_arr, strict=True):
            buckets.setdefault(val, []).append(float(target))
        self.mapping_ = {}
        for cat, targets in buckets.items():
            cnt = len(targets)
            self.mapping_[cat] = (sum(targets) + self.smoothing * self.global_mean_) / (cnt + self.smoothing)
        return self

    def transform(self, values: list[str]) -> np.ndarray:
        return np.asarray([self.mapping_.get(v, self.global_mean_) for v in values], dtype=float)


def run_experiment() -> dict:
    rng = np.random.default_rng(6)
    cats = ["north", "south", "east", "west"]
    probs = {"north": 0.2, "south": 0.5, "east": 0.75, "west": 0.35}
    train_cats = [cats[int(i)] for i in rng.integers(0, len(cats), size=120)]
    y_train = np.asarray([rng.random() < probs[c] for c in train_cats], dtype=float)
    test_cats = ["north", "east", "unseen_region"]

    ohe = OneHotEncoderNP().fit(train_cats)
    ohe_te = ohe.transform(test_cats)
    te = TargetEncoderNP(smoothing=10.0).fit(train_cats, y_train)
    te_vals = te.transform(test_cats)
    return build_result(
        task_id="ML-006",
        title=str(EXPERIMENT_META["title"]),
        parameters={"train_rows": len(train_cats), "smoothing": 10.0},
        metrics={
            "ohe_shape": list(ohe_te.shape),
            "unseen_ohe_row_sum": float(ohe_te[-1].sum()),
            "target_encoded_test": [round(float(v), 4) for v in te_vals],
            "unseen_fallback_equals_global": bool(np.isclose(te_vals[-1], te.global_mean_)),
        },
        observations=[
            "Unseen test category mapped cleanly to all-zeros (one-hot) and global mean (target encoder).",
            "Bayesian smoothing shrank finite-sample category estimates toward the prior mean.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
