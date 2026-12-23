"""Optimal threshold decision stump minimizing weighted Gini or Entropy impurity."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "ML-013",
    "title": "Gini & Entropy Decision Stump",
    "category": "ml_engineering",
    "problem_statement": (
        "Find the single best (feature, threshold, polarity) axis-aligned split on binary "
        "labels minimizing weighted Gini impurity or Shannon entropy."
    ),
    "explanation": (
        "Evaluates candidate midpoint thresholds across each sorted feature column using "
        "prefix sums of sample weights and class-1 weights in O(n) per feature, avoiding "
        "repeated array slicing and supporting boosting sample weights directly."
    ),
    "time_complexity": "O(d * n log n) sorting each feature column",
    "space_complexity": "O(n) sorted prefix buffers",
    "applications": [
        "Base weak learner for AdaBoost ensembles",
        "Fast interpretable single-rule threshold screening",
        "Split-criterion building block for CART decision trees",
    ],
    "limitations": [
        "Axis-aligned single split cannot model diagonal or XOR interactions.",
        "Continuous features with all unique values evaluate n - 1 candidates.",
    ],
    "example_input": "200 2-feature binary samples with separating boundary on x0",
    "example_output": "Matching optimal feature and threshold for Gini and Entropy criteria",
}


def _impurity(p1: np.ndarray, criterion: str) -> np.ndarray:
    p1 = np.clip(p1, 0.0, 1.0)
    p0 = 1.0 - p1
    if criterion == "gini":
        return np.asarray(1.0 - (p0 * p0 + p1 * p1), dtype=float)
    eps = 1e-12
    h = np.zeros_like(p1)
    m0 = p0 > eps
    m1 = p1 > eps
    h[m0] -= p0[m0] * np.log2(p0[m0])
    h[m1] -= p1[m1] * np.log2(p1[m1])
    return np.asarray(h, dtype=float)


def fit_decision_stump(
    X: np.ndarray,
    y: np.ndarray,
    sample_weight: np.ndarray | None = None,
    criterion: str = "gini",
) -> dict[str, float | int]:
    """Return best split dictionary for binary y in {0, 1}."""
    arr = np.asarray(X, dtype=float)
    y_bin = np.asarray(y, dtype=float)
    n, d = arr.shape
    w = np.full(n, 1.0 / n, dtype=float) if sample_weight is None else np.asarray(sample_weight, dtype=float)
    w = w / np.sum(w)
    parent_imp = float(_impurity(np.array([np.sum(w * y_bin)]), criterion)[0])

    best_gain = -1.0
    best_feat = 0
    best_thr = 0.0
    best_left_val = 0
    best_right_val = 1

    for feat in range(d):
        order = np.argsort(arr[:, feat])
        vals = arr[order, feat]
        ws = w[order]
        wy = ws * y_bin[order]
        cum_w = np.cumsum(ws)[:-1]
        cum_wy = np.cumsum(wy)[:-1]
        distinct = vals[:-1] != vals[1:]
        if not np.any(distinct):
            continue
        lw = cum_w[distinct]
        rw = 1.0 - lw
        lp = cum_wy[distinct] / np.clip(lw, 1e-12, None)
        rp = (np.sum(wy) - cum_wy[distinct]) / np.clip(rw, 1e-12, None)
        child_imp = lw * _impurity(lp, criterion) + rw * _impurity(rp, criterion)
        gains = parent_imp - child_imp
        idx = int(np.argmax(gains))
        if float(gains[idx]) > best_gain:
            orig_pos = int(np.where(distinct)[0][idx])
            best_gain = float(gains[idx])
            best_feat = feat
            best_thr = float(0.5 * (vals[orig_pos] + vals[orig_pos + 1]))
            best_left_val = int(lp[idx] >= 0.5)
            best_right_val = int(rp[idx] >= 0.5)

    return {
        "feature": best_feat,
        "threshold": best_thr,
        "left_class": best_left_val,
        "right_class": best_right_val,
        "gain": best_gain,
    }


def predict_stump(X: np.ndarray, stump: dict[str, float | int]) -> np.ndarray:
    arr = np.asarray(X, dtype=float)
    left = arr[:, int(stump["feature"])] <= float(stump["threshold"])
    return np.where(left, int(stump["left_class"]), int(stump["right_class"])).astype(int)


def run_experiment() -> dict:
    rng = np.random.default_rng(13)
    X = rng.normal(size=(200, 3))
    y = (X[:, 1] > 0.25).astype(int)
    g_stump = fit_decision_stump(X, y, criterion="gini")
    e_stump = fit_decision_stump(X, y, criterion="entropy")
    g_acc = float(np.mean(predict_stump(X, g_stump) == y))
    e_acc = float(np.mean(predict_stump(X, e_stump) == y))
    return build_result(
        task_id="ML-013",
        title=str(EXPERIMENT_META["title"]),
        parameters={"samples": len(X), "features": 3},
        metrics={
            "gini_feature": g_stump["feature"],
            "gini_threshold": round(float(g_stump["threshold"]), 4),
            "gini_accuracy": round(g_acc, 4),
            "entropy_feature": e_stump["feature"],
            "entropy_accuracy": round(e_acc, 4),
        },
        observations=[
            "Both Gini and Entropy stumps recovered true feature index 1 near threshold 0.25.",
            "Vectorized prefix sums evaluated every candidate threshold in O(n log n) per feature.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
