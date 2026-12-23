"""Precision-Recall AUC and optimal F1 decision threshold tuner."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "ML-024",
    "title": "PR-AUC & F1 Threshold Tuner",
    "category": "ml_engineering",
    "problem_statement": (
        "Evaluate imbalanced binary classifiers using Precision-Recall AUC and select the "
        "probability cutoff maximizing F1 score instead of defaulting blindly to 0.5."
    ),
    "explanation": (
        "Sorts predicted probabilities descending, accumulates true/false positives via "
        "cumsum to trace precision and recall at every threshold, integrates average precision "
        "via trapezoidal/step sum, and picks the threshold with highest F1."
    ),
    "time_complexity": "O(n log n) sorting scores",
    "space_complexity": "O(n) precision and recall vectors",
    "applications": [
        "Fraud detection and rare-event alerting",
        "Defect screening under heavy class imbalance",
        "Post-training operating threshold calibration",
    ],
    "limitations": [
        "Tuning threshold on the final test set leaks optimism; use validation folds.",
        "F1 weights precision and recall equally rather than asymmetric business costs.",
    ],
    "example_input": "400 imbalanced binary labels (~12% positive) with continuous scores",
    "example_output": "PR-AUC and tuned F1 outperforming default 0.5 threshold",
}


def precision_recall_curve_np(
    y_true: np.ndarray,
    y_scores: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    yt = np.asarray(y_true, dtype=int)
    ys = np.asarray(y_scores, dtype=float)
    order = np.argsort(-ys)
    yt_sorted = yt[order]
    thresholds = ys[order]
    tp = np.cumsum(yt_sorted)
    fp = np.cumsum(1 - yt_sorted)
    total_pos = max(int(np.sum(yt)), 1)
    precision = tp / np.clip(tp + fp, 1, None)
    recall = tp / total_pos
    precision = np.concatenate(([1.0], precision))
    recall = np.concatenate(([0.0], recall))
    return precision, recall, thresholds


def pr_auc_score(y_true: np.ndarray, y_scores: np.ndarray) -> float:
    precision, recall, _ = precision_recall_curve_np(y_true, y_scores)
    return float(np.sum((recall[1:] - recall[:-1]) * precision[1:]))


def tune_f1_threshold(y_true: np.ndarray, y_scores: np.ndarray) -> dict[str, float]:
    precision, recall, thresholds = precision_recall_curve_np(y_true, y_scores)
    p, r = precision[1:], recall[1:]
    denom = p + r
    f1 = np.where(denom > 0.0, 2.0 * p * r / np.clip(denom, 1e-12, None), 0.0)
    best_idx = int(np.argmax(f1))
    return {
        "best_threshold": float(thresholds[best_idx]),
        "best_f1": float(f1[best_idx]),
        "precision": float(p[best_idx]),
        "recall": float(r[best_idx]),
    }


def run_experiment() -> dict:
    rng = np.random.default_rng(24)
    y = (rng.random(400) < 0.12).astype(int)
    scores = np.clip(0.25 + 0.42 * y + rng.normal(0.0, 0.18, size=400), 0.0, 1.0)
    ap = pr_auc_score(y, scores)
    tuned = tune_f1_threshold(y, scores)
    pred_def = (scores >= 0.5).astype(int)
    tp = int(np.sum((pred_def == 1) & (y == 1)))
    fp = int(np.sum((pred_def == 1) & (y == 0)))
    fn = int(np.sum((pred_def == 0) & (y == 1)))
    def_f1 = 0.0 if (2 * tp + fp + fn) == 0 else (2 * tp) / (2 * tp + fp + fn)
    return build_result(
        task_id="ML-024",
        title=str(EXPERIMENT_META["title"]),
        parameters={"samples": 400, "positive_rate": round(float(y.mean()), 3)},
        metrics={
            "pr_auc": round(ap, 4),
            "default_05_f1": round(def_f1, 4),
            "tuned_f1": round(tuned["best_f1"], 4),
            "best_threshold": round(tuned["best_threshold"], 4),
        },
        observations=[
            f"PR-AUC={ap:.4f} exceeded the 0.12 base positive prevalence by a wide margin.",
            f"Threshold tuning ({tuned['best_threshold']:.3f}) improved F1 from {def_f1:.4f} to {tuned['best_f1']:.4f}.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
