"""Bootstrap-aggregated Random Forest binary classifier in pure NumPy."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json
from experiments.ml_engineering.decision_tree import DecisionTreeBinary

EXPERIMENT_META = {
    "id": "ML-015",
    "title": "Random Forest Binary Ensemble",
    "category": "ml_engineering",
    "problem_statement": (
        "Reduce single-tree variance on noisy non-linear classification tasks by "
        "averaging predictions across bootstrap-sampled, feature-subsampled CART trees."
    ),
    "explanation": (
        "Draws T independent bootstrap samples with replacement and trains depth-limited "
        "DecisionTreeBinary estimators considering sqrt(d) random features per split. "
        "Final probabilities average individual tree leaf posteriors."
    ),
    "time_complexity": "O(T * depth * sqrt(d) * n log n)",
    "space_complexity": "O(T * 2^depth) tree nodes",
    "applications": [
        "Robust baseline classifier for tabular datasets",
        "Variance reduction over single greedy decision trees",
        "Handling non-linear feature interactions without scaling",
    ],
    "limitations": [
        "Pure-Python tree nodes are slower than Cython/C++ implementations on large n.",
        "Averaging probabilities sacrifices single-tree human readability.",
    ],
    "example_input": "240 noisy 4-feature binary samples split 170/70",
    "example_output": "15-tree forest outperforming or matching individual CART tree",
}


class RandomForestBinary:
    def __init__(
        self,
        n_estimators: int = 15,
        max_depth: int = 4,
        seed: int = 0,
    ) -> None:
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.seed = seed
        self.trees_: list[DecisionTreeBinary] = []

    def fit(self, X: np.ndarray, y: np.ndarray) -> RandomForestBinary:
        arr = np.asarray(X, dtype=float)
        yb = np.asarray(y, dtype=int)
        n, d = arr.shape
        max_feats = max(1, int(np.sqrt(d)))
        rng = np.random.default_rng(self.seed)
        self.trees_ = []
        for idx in range(self.n_estimators):
            sample_idx = rng.integers(0, n, size=n)
            tree = DecisionTreeBinary(
                max_depth=self.max_depth,
                max_features=max_feats,
                seed=self.seed + idx + 1,
            )
            tree.fit(arr[sample_idx], yb[sample_idx])
            self.trees_.append(tree)
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        preds = np.vstack([t.predict_proba(X) for t in self.trees_])
        return np.asarray(np.mean(preds, axis=0), dtype=float)

    def predict(self, X: np.ndarray) -> np.ndarray:
        return (self.predict_proba(X) >= 0.5).astype(int)


def run_experiment() -> dict:
    rng = np.random.default_rng(15)
    X = rng.normal(size=(240, 4))
    score = X[:, 0] * X[:, 1] + 0.7 * X[:, 2] - 0.5 * X[:, 3] ** 2
    y = (score + rng.normal(scale=0.35, size=240) > 0.0).astype(int)
    X_tr, X_te, y_tr, y_te = X[:170], X[170:], y[:170], y[170:]

    single = DecisionTreeBinary(max_depth=4, seed=15).fit(X_tr, y_tr)
    forest = RandomForestBinary(n_estimators=15, max_depth=4, seed=15).fit(X_tr, y_tr)
    single_acc = float(np.mean(single.predict(X_te) == y_te))
    forest_acc = float(np.mean(forest.predict(X_te) == y_te))
    return build_result(
        task_id="ML-015",
        title=str(EXPERIMENT_META["title"]),
        parameters={"samples": 240, "n_estimators": 15, "max_depth": 4},
        metrics={
            "single_tree_accuracy": round(single_acc, 4),
            "random_forest_accuracy": round(forest_acc, 4),
            "n_trees_trained": len(forest.trees_),
        },
        observations=[
            f"15-tree ensemble reached {forest_acc:.4f} vs single tree {single_acc:.4f} on holdout data.",
            "Bootstrap sampling plus sqrt(d) feature subsampling decorrelated individual trees.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
