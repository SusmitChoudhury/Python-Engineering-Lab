"""Depth-limited CART binary decision tree classifier in pure NumPy."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "ML-014",
    "title": "Depth-Limited CART Decision Tree",
    "category": "ml_engineering",
    "problem_statement": (
        "Recursively partition non-linearly separable binary tabular data into pure leaf "
        "regions using greedy Gini impurity reduction bounded by max_depth and min_samples_split."
    ),
    "explanation": (
        "Builds a binary tree of threshold nodes via vectorized sorted Gini scans at each "
        "node, optionally subsampling features (max_features) so Random Forests can reuse "
        "the exact same estimator directly."
    ),
    "time_complexity": "O(depth * d * n log n) worst case",
    "space_complexity": "O(2^depth) nodes",
    "applications": [
        "Interpretable rule-based binary classification",
        "Capturing non-linear XOR and threshold interactions",
        "Base estimator for bagged tree ensembles",
    ],
    "limitations": [
        "Deep unpruned trees overfit noisy labels rapidly.",
        "Greedy axis-aligned splits produce high variance under small data perturbations.",
    ],
    "example_input": "240 synthetic XOR-quadrant 2D binary samples",
    "example_output": "Depth-3 tree achieving > 0.90 holdout accuracy on XOR structure",
}


@dataclass
class _Node:
    prob: float
    feature: int | None = None
    threshold: float = 0.0
    left: _Node | None = None
    right: _Node | None = None


def _best_split(
    X: np.ndarray,
    y: np.ndarray,
    features: np.ndarray,
) -> tuple[int | None, float, float]:
    n = len(y)
    p = float(np.mean(y))
    parent_gini = 2.0 * p * (1.0 - p)
    best_gain = 1e-9
    best_feat: int | None = None
    best_thr = 0.0
    total_pos = float(np.sum(y))

    for feat in features:
        order = np.argsort(X[:, feat])
        vals = X[order, feat]
        ys = y[order]
        distinct = vals[:-1] != vals[1:]
        if not np.any(distinct):
            continue
        lc = np.arange(1, n, dtype=float)[distinct]
        rc = n - lc
        lp = np.cumsum(ys)[:-1][distinct] / lc
        rp = (total_pos - np.cumsum(ys)[:-1][distinct]) / rc
        child_gini = (lc / n) * (2.0 * lp * (1.0 - lp)) + (rc / n) * (2.0 * rp * (1.0 - rp))
        gains = parent_gini - child_gini
        idx = int(np.argmax(gains))
        if float(gains[idx]) > best_gain:
            pos = int(np.where(distinct)[0][idx])
            best_gain = float(gains[idx])
            best_feat = int(feat)
            best_thr = float(0.5 * (vals[pos] + vals[pos + 1]))
    return best_feat, best_thr, best_gain


class DecisionTreeBinary:
    def __init__(
        self,
        max_depth: int = 4,
        min_samples_split: int = 4,
        max_features: int | None = None,
        seed: int = 0,
    ) -> None:
        self.max_depth = max_depth
        self.min_samples_split = min_samples_split
        self.max_features = max_features
        self.seed = seed
        self.root_: _Node | None = None

    def fit(self, X: np.ndarray, y: np.ndarray) -> DecisionTreeBinary:
        arr = np.asarray(X, dtype=float)
        yb = np.asarray(y, dtype=float)
        rng = np.random.default_rng(self.seed)
        self.root_ = self._grow(arr, yb, 0, rng)
        return self

    def _grow(self, X: np.ndarray, y: np.ndarray, depth: int, rng: np.random.Generator) -> _Node:
        prob = float(np.mean(y))
        if depth >= self.max_depth or len(y) < self.min_samples_split or prob in (0.0, 1.0):
            return _Node(prob=prob)
        d = X.shape[1]
        if self.max_features is not None and self.max_features < d:
            feats = rng.choice(d, size=self.max_features, replace=False)
        else:
            feats = np.arange(d)
        feat, thr, _ = _best_split(X, y, feats)
        if feat is None:
            return _Node(prob=prob)
        mask = X[:, feat] <= thr
        if not np.any(mask) or np.all(mask):
            return _Node(prob=prob)
        return _Node(
            prob=prob,
            feature=feat,
            threshold=thr,
            left=self._grow(X[mask], y[mask], depth + 1, rng),
            right=self._grow(X[~mask], y[~mask], depth + 1, rng),
        )

    def _predict_one(self, row: np.ndarray, node: _Node) -> float:
        cur = node
        while cur.feature is not None:
            assert cur.left is not None and cur.right is not None
            cur = cur.left if row[cur.feature] <= cur.threshold else cur.right
        return cur.prob

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        assert self.root_ is not None
        arr = np.asarray(X, dtype=float)
        return np.asarray([self._predict_one(r, self.root_) for r in arr], dtype=float)

    def predict(self, X: np.ndarray) -> np.ndarray:
        return (self.predict_proba(X) >= 0.5).astype(int)


def run_experiment() -> dict:
    rng = np.random.default_rng(14)
    X = rng.uniform(-2.0, 2.0, size=(240, 2))
    y = ((X[:, 0] * X[:, 1]) > 0.0).astype(int)
    tree = DecisionTreeBinary(max_depth=3, seed=14).fit(X[:180], y[:180])
    train_acc = float(np.mean(tree.predict(X[:180]) == y[:180]))
    test_acc = float(np.mean(tree.predict(X[180:]) == y[180:]))
    return build_result(
        task_id="ML-014",
        title=str(EXPERIMENT_META["title"]),
        parameters={"samples": 240, "max_depth": 3},
        metrics={"train_accuracy": round(train_acc, 4), "test_accuracy": round(test_acc, 4)},
        observations=[
            f"Depth-3 CART tree cleanly learned non-linear XOR quadrants (test acc={test_acc:.4f}).",
            "Feature subsampling hook enables direct reuse inside RandomForestBinary.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
