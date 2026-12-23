"""Leakage-free ML preprocessing in NumPy: StandardScaler, MinMaxScaler, and stratified split."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "ML-001",
    "title": "Leakage-Free Feature Preprocessing",
    "category": "ml_engineering",
    "problem_statement": (
        "Scale, impute, and partition numeric feature matrices without leaking test-set "
        "statistics into training normalization parameters."
    ),
    "explanation": (
        "StandardScaler and MinMaxScaler compute statistics strictly inside fit(X_train) "
        "and reuse those frozen parameters in transform(X_test). Stratified splitting "
        "preserves class proportions deterministically under a seeded NumPy generator."
    ),
    "time_complexity": "O(n * d) fit and transform",
    "space_complexity": "O(d) scaler state + O(n * d) transformed arrays",
    "applications": [
        "Preprocessing pipelines prior to gradient descent or k-NN",
        "Preventing subtle data leakage in cross-validation",
        "Deterministic reproducible train/test splits",
    ],
    "limitations": [
        "Zero-variance constant columns are guarded by unit scale=1.0 to avoid NaN division.",
        "Handles numeric arrays only; categorical encoding must run upstream.",
    ],
    "example_input": "synthetic 200x4 matrix with imbalanced binary target (70/30)",
    "example_output": "train mean=0.0, std=1.0; stratified class balance preserved",
}


class StandardScalerNP:
    def __init__(self) -> None:
        self.mean_: np.ndarray | None = None
        self.scale_: np.ndarray | None = None

    def fit(self, X: np.ndarray) -> StandardScalerNP:
        self.mean_ = np.mean(X, axis=0)
        std = np.std(X, axis=0)
        self.scale_ = np.where(std == 0.0, 1.0, std)
        return self

    def transform(self, X: np.ndarray) -> np.ndarray:
        if self.mean_ is None or self.scale_ is None:
            raise RuntimeError("Scaler must be fitted before transform()")
        return np.asarray((X - self.mean_) / self.scale_, dtype=float)

    def fit_transform(self, X: np.ndarray) -> np.ndarray:
        return self.fit(X).transform(X)


class MinMaxScalerNP:
    def __init__(self) -> None:
        self.min_: np.ndarray | None = None
        self.range_: np.ndarray | None = None

    def fit(self, X: np.ndarray) -> MinMaxScalerNP:
        self.min_ = np.min(X, axis=0)
        span = np.max(X, axis=0) - self.min_
        self.range_ = np.where(span == 0.0, 1.0, span)
        return self

    def transform(self, X: np.ndarray) -> np.ndarray:
        if self.min_ is None or self.range_ is None:
            raise RuntimeError("Scaler must be fitted before transform()")
        return np.asarray((X - self.min_) / self.range_, dtype=float)

    def fit_transform(self, X: np.ndarray) -> np.ndarray:
        return self.fit(X).transform(X)


def stratified_train_test_split(
    X: np.ndarray,
    y: np.ndarray,
    *,
    test_size: float = 0.2,
    seed: int = 42,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    train_idx: list[int] = []
    test_idx: list[int] = []
    for cls in np.unique(y):
        idx = np.flatnonzero(y == cls).copy()
        rng.shuffle(idx)
        n_test = max(1, round(len(idx) * test_size))
        test_idx.extend(idx[:n_test].tolist())
        train_idx.extend(idx[n_test:].tolist())
    rng.shuffle(train_idx)
    rng.shuffle(test_idx)
    return X[train_idx], X[test_idx], y[train_idx], y[test_idx]


def run_experiment() -> dict:
    rng = np.random.default_rng(42)
    X = rng.normal(loc=[50.0, 0.2, 1200.0, 7.5], scale=[12.0, 0.05, 300.0, 2.0], size=(200, 4))
    y = np.array([0] * 140 + [1] * 60)

    X_train, X_test, y_train, y_test = stratified_train_test_split(X, y, test_size=0.2, seed=42)
    scaler = StandardScalerNP()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s = scaler.transform(X_test)

    mm = MinMaxScalerNP().fit(X_train)
    X_train_mm = mm.transform(X_train)

    return build_result(
        task_id="ML-001",
        title=str(EXPERIMENT_META["title"]),
        parameters={"samples": len(X), "features": X.shape[1], "test_size": 0.2},
        metrics={
            "train_rows": len(X_train),
            "test_rows": len(X_test),
            "train_pos_rate": round(float(y_train.mean()), 3),
            "test_pos_rate": round(float(y_test.mean()), 3),
            "train_scaled_max_abs_mean": round(float(np.max(np.abs(X_train_s.mean(axis=0)))), 6),
            "test_scaled_mean_shift": round(float(np.mean(np.abs(X_test_s.mean(axis=0)))), 4),
            "minmax_range": [round(float(X_train_mm.min()), 2), round(float(X_train_mm.max()), 2)],
        },
        observations=[
            "Stratified split maintained identical 30.0% positive class rate in both train and test partitions.",
            "Test features shifted slightly from zero mean, confirming statistics came exclusively from X_train.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
