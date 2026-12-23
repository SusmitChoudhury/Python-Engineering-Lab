"""ML evaluation metrics: confusion matrix, precision/recall/F1, ROC-AUC, and k-fold CV."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json
from experiments.ml_engineering.classification import LogisticRegressionNP, generate_binary_dataset
from experiments.ml_engineering.preprocessing import StandardScalerNP

EXPERIMENT_META = {
    "id": "ML-004",
    "title": "Model Evaluation & Cross-Validation",
    "category": "ml_engineering",
    "problem_statement": (
        "Assess classifier reliability rigorously beyond raw accuracy using confusion "
        "matrices, precision, recall, F1, exact rank-based ROC-AUC, and k-fold CV."
    ),
    "explanation": (
        "ROC-AUC is computed via the Mann-Whitney U rank statistic, which is invariant "
        "to probability calibration monotonic shifts. Stratified K-Fold fits feature "
        "scalers strictly inside each training fold to prevent leakage."
    ),
    "time_complexity": "ROC-AUC O(n log n); K-Fold O(K * fit_cost)",
    "space_complexity": "O(n)",
    "applications": [
        "Imbalanced binary classification triage",
        "Variance estimation across cross-validation folds",
        "Automated model regression gates in CI",
    ],
    "limitations": [
        "ROC-AUC can look optimistic on severely imbalanced data compared to PR-AUC.",
        "Fixed 0.5 threshold ignores domain-specific false-positive/false-negative costs.",
    ],
    "example_input": "5-fold CV over 300 binary samples using LogisticRegressionNP",
    "example_output": "mean F1, mean ROC-AUC, and fold std deviation",
}


def confusion_matrix_binary(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, int]:
    tp = int(np.sum((y_true == 1) & (y_pred == 1)))
    tn = int(np.sum((y_true == 0) & (y_pred == 0)))
    fp = int(np.sum((y_true == 0) & (y_pred == 1)))
    fn = int(np.sum((y_true == 1) & (y_pred == 0)))
    return {"tp": tp, "tn": tn, "fp": fp, "fn": fn}


def classification_report(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    cm = confusion_matrix_binary(y_true, y_pred)
    total = max(1, cm["tp"] + cm["tn"] + cm["fp"] + cm["fn"])
    acc = (cm["tp"] + cm["tn"]) / total
    prec = cm["tp"] / (cm["tp"] + cm["fp"]) if (cm["tp"] + cm["fp"]) else 0.0
    rec = cm["tp"] / (cm["tp"] + cm["fn"]) if (cm["tp"] + cm["fn"]) else 0.0
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
    return {
        "accuracy": round(acc, 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1": round(f1, 4),
    }


def roc_auc_score_np(y_true: np.ndarray, y_score: np.ndarray) -> float:
    pos = y_true == 1
    neg = y_true == 0
    n_pos = int(np.sum(pos))
    n_neg = int(np.sum(neg))
    if n_pos == 0 or n_neg == 0:
        return 0.5
    order = np.argsort(y_score)
    ranks = np.empty_like(order, dtype=float)
    ranks[order] = np.arange(1, len(y_score) + 1, dtype=float)
    # Tie averaging
    sorted_scores = y_score[order]
    i = 0
    while i < len(sorted_scores):
        j = i
        while j + 1 < len(sorted_scores) and sorted_scores[j + 1] == sorted_scores[i]:
            j += 1
        if j > i:
            avg_rank = 0.5 * (i + j) + 1.0
            ranks[order[i : j + 1]] = avg_rank
        i = j + 1
    sum_pos_ranks = float(np.sum(ranks[pos]))
    return round((sum_pos_ranks - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg), 4)


def stratified_kfold_indices(y: np.ndarray, k: int = 5, seed: int = 42) -> list[tuple[np.ndarray, np.ndarray]]:
    rng = np.random.default_rng(seed)
    folds: list[list[int]] = [[] for _ in range(k)]
    for cls in np.unique(y):
        idx = np.flatnonzero(y == cls).copy()
        rng.shuffle(idx)
        for pos, item in enumerate(idx):
            folds[pos % k].append(int(item))
    splits: list[tuple[np.ndarray, np.ndarray]] = []
    for i in range(k):
        val_idx = np.array(folds[i], dtype=int)
        tr_idx = np.array([x for j, f in enumerate(folds) if j != i for x in f], dtype=int)
        splits.append((tr_idx, val_idx))
    return splits


def run_experiment() -> dict:
    X, y = generate_binary_dataset(300, seed=19)
    f1s: list[float] = []
    aucs: list[float] = []
    for tr_idx, va_idx in stratified_kfold_indices(y, k=5, seed=19):
        scaler = StandardScalerNP()
        X_tr = scaler.fit_transform(X[tr_idx])
        X_va = scaler.transform(X[va_idx])
        clf = LogisticRegressionNP().fit(X_tr, y[tr_idx])
        probs = clf.predict_proba(X_va)
        preds = (probs >= 0.5).astype(int)
        f1s.append(classification_report(y[va_idx], preds)["f1"])
        aucs.append(roc_auc_score_np(y[va_idx], probs))

    return build_result(
        task_id="ML-004",
        title=EXPERIMENT_META["title"],
        parameters={"folds": 5, "samples": 300, "model": "LogisticRegressionNP"},
        metrics={
            "cv_mean_f1": round(float(np.mean(f1s)), 4),
            "cv_std_f1": round(float(np.std(f1s)), 4),
            "cv_mean_roc_auc": round(float(np.mean(aucs)), 4),
            "cv_std_roc_auc": round(float(np.std(aucs)), 4),
        },
        observations=[
            "StandardScaler was refit independently inside each fold to prevent cross-fold leakage.",
            f"5-fold CV achieved mean F1={np.mean(f1s):.4f} and mean ROC-AUC={np.mean(aucs):.4f}.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
