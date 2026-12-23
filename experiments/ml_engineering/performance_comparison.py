"""Reproducible multi-model benchmark comparison across accuracy, F1, ROC-AUC, and fit latency."""

from __future__ import annotations

import time
from typing import Any

from experiments._base import build_result, emit_json
from experiments.ml_engineering.classification import (
    GaussianNaiveBayesNP,
    KNNClassifierNP,
    LogisticRegressionNP,
    generate_binary_dataset,
)
from experiments.ml_engineering.model_evaluation import classification_report, roc_auc_score_np
from experiments.ml_engineering.preprocessing import StandardScalerNP, stratified_train_test_split

EXPERIMENT_META = {
    "id": "ML-005",
    "title": "Model Performance Comparison Harness",
    "category": "ml_engineering",
    "problem_statement": (
        "Evaluate candidate classification models under identical data splits, preprocessing, "
        "evaluation metrics, and measured fit/predict latency budgets."
    ),
    "explanation": (
        "Standardizes the evaluation loop across Logistic Regression, Gaussian Naive Bayes, "
        "and k-NN so practitioners can trade off predictive quality against inference cost "
        "using measured evidence rather than intuition."
    ),
    "time_complexity": "Sum of candidate model fit and predict costs",
    "space_complexity": "O(n * d) shared split matrix",
    "applications": [
        "Model selection gates before deployment",
        "Latency-vs-quality Pareto evaluation",
        "Automated experiment tracking reports",
    ],
    "limitations": [
        "Single holdout split reflects synthetic Gaussian clusters; real datasets require K-Fold CV.",
        "Default hyperparameters are evaluated without tuning sweeps.",
    ],
    "example_input": "500 synthetic samples comparing LogisticRegression, GaussianNB, k-NN(k=7)",
    "example_output": "ranked leaderboard by ROC-AUC alongside measured fit/predict ms",
}


def compare_classifiers(n_samples: int = 500, seed: int = 99) -> list[dict[str, Any]]:
    X, y = generate_binary_dataset(n_samples, seed=seed)
    X_tr, X_te, y_tr, y_te = stratified_train_test_split(X, y, test_size=0.25, seed=seed)
    scaler = StandardScalerNP()
    X_tr_s = scaler.fit_transform(X_tr)
    X_te_s = scaler.transform(X_te)

    candidates = [
        ("LogisticRegressionNP", LogisticRegressionNP(lr=0.15, epochs=350, l2=0.1)),
        ("GaussianNaiveBayesNP", GaussianNaiveBayesNP()),
        ("KNNClassifierNP(k=7)", KNNClassifierNP(k=7)),
    ]

    results: list[dict[str, Any]] = []
    for name, model in candidates:
        t0 = time.perf_counter_ns()
        model.fit(X_tr_s, y_tr)
        fit_ms = (time.perf_counter_ns() - t0) / 1_000_000.0

        t1 = time.perf_counter_ns()
        probs = model.predict_proba(X_te_s)
        pred_ms = (time.perf_counter_ns() - t1) / 1_000_000.0

        preds = (probs >= 0.5).astype(int)
        rep = classification_report(y_te, preds)
        auc = roc_auc_score_np(y_te, probs)
        results.append(
            {
                "model": name,
                **rep,
                "roc_auc": auc,
                "fit_ms": round(fit_ms, 3),
                "predict_ms": round(pred_ms, 3),
            }
        )
    results.sort(key=lambda r: (-float(r["roc_auc"]), float(r["predict_ms"])))
    return results


def run_experiment() -> dict:
    board = compare_classifiers(n_samples=500, seed=99)
    winner = board[0]
    fastest_pred = min(board, key=lambda r: float(r["predict_ms"]))

    return build_result(
        task_id="ML-005",
        title=EXPERIMENT_META["title"],
        parameters={"samples": 500, "test_size": 0.25, "models_compared": len(board)},
        metrics={
            "top_model_by_auc": winner["model"],
            "top_roc_auc": winner["roc_auc"],
            "top_f1": winner["f1"],
            "fastest_inference_model": fastest_pred["model"],
            "fastest_predict_ms": fastest_pred["predict_ms"],
            "leaderboard": board,
        },
        observations=[
            f"Top ROC-AUC ({winner['roc_auc']}) achieved by {winner['model']} under default hyperparameters.",
            f"Fastest inference ({fastest_pred['predict_ms']} ms) recorded by {fastest_pred['model']}.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
