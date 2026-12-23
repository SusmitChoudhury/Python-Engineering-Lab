"""Unit tests for all Machine Learning Engineering experiments (ML-001 through ML-005)."""

from __future__ import annotations

import numpy as np
from experiments.ml_engineering.classification import (
    GaussianNaiveBayesNP,
    KNNClassifierNP,
    LogisticRegressionNP,
    generate_binary_dataset,
)
from experiments.ml_engineering.model_evaluation import (
    classification_report,
    confusion_matrix_binary,
    roc_auc_score_np,
    stratified_kfold_indices,
)
from experiments.ml_engineering.performance_comparison import compare_classifiers
from experiments.ml_engineering.preprocessing import (
    MinMaxScalerNP,
    StandardScalerNP,
    stratified_train_test_split,
)
from experiments.ml_engineering.regression import (
    RidgeClosedForm,
    RidgeGradientDescent,
    regression_metrics,
)


def test_preprocessing_scalers_and_stratified_split() -> None:
    X = np.array([[1.0, 10.0], [2.0, 10.0], [3.0, 10.0], [4.0, 10.0], [5.0, 10.0], [6.0, 10.0]])
    y = np.array([0, 0, 0, 1, 1, 1])
    X_tr, _X_te, y_tr, y_te = stratified_train_test_split(X, y, test_size=0.33, seed=1)
    assert y_tr.mean() == y_te.mean()
    std_s = StandardScalerNP().fit_transform(X_tr)
    assert np.allclose(std_s.mean(axis=0), 0.0, atol=1e-7)
    assert np.all(np.isfinite(std_s))  # constant column guarded
    mm = MinMaxScalerNP().fit_transform(X_tr)
    assert mm.min() >= 0.0 and mm.max() <= 1.0


def test_regression_closed_form_matches_gradient_descent() -> None:
    rng = np.random.default_rng(7)
    X = rng.normal(size=(250, 3))
    y = 2.0 + X @ np.array([1.5, -2.5, 0.7]) + rng.normal(scale=0.3, size=250)
    scaler = StandardScalerNP().fit(X)
    Xs = scaler.transform(X)
    cf = RidgeClosedForm(alpha=0.5).fit(Xs, y)
    gd = RidgeGradientDescent(alpha=0.5, lr=0.1, epochs=400).fit(Xs, y)
    assert cf.coef_ is not None and gd.coef_ is not None
    assert np.allclose(cf.coef_, gd.coef_, atol=1e-3)
    assert regression_metrics(y, cf.predict(Xs))["r2"] > 0.95


def test_classification_models_separate_synthetic_clusters() -> None:
    X, y = generate_binary_dataset(240, seed=11)
    X_tr, X_te, y_tr, y_te = stratified_train_test_split(X, y, test_size=0.25, seed=11)
    sc = StandardScalerNP()
    X_tr_s = sc.fit_transform(X_tr)
    X_te_s = sc.transform(X_te)
    for model in (LogisticRegressionNP(), GaussianNaiveBayesNP(), KNNClassifierNP(k=5)):
        acc = float(np.mean(model.fit(X_tr_s, y_tr).predict(X_te_s) == y_te))
        assert acc >= 0.85


def test_evaluation_metrics_and_kfold() -> None:
    y_true = np.array([0, 0, 1, 1])
    y_pred = np.array([0, 1, 1, 1])
    cm = confusion_matrix_binary(y_true, y_pred)
    assert cm == {"tp": 2, "tn": 1, "fp": 1, "fn": 0}
    rep = classification_report(y_true, y_pred)
    assert rep["recall"] == 1.0
    assert roc_auc_score_np(y_true, np.array([0.1, 0.2, 0.8, 0.9])) == 1.0
    folds = stratified_kfold_indices(np.array([0] * 10 + [1] * 10), k=5, seed=4)
    assert len(folds) == 5
    assert all(len(va) == 4 for _, va in folds)


def test_comparison_harness_ranks_models() -> None:
    board = compare_classifiers(n_samples=200, seed=17)
    assert len(board) == 3
    assert board[0]["roc_auc"] >= board[-1]["roc_auc"]
    assert all(0.0 <= row["f1"] <= 1.0 for row in board)
