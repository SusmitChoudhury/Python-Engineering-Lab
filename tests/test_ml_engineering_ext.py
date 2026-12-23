"""Unit tests for extended Machine Learning Engineering experiments (ML-006 through ML-031)."""

from __future__ import annotations

import ast
import importlib
from pathlib import Path

import numpy as np
import pytest
from experiments.ml_engineering.adaboost_binary import AdaBoostBinary
from experiments.ml_engineering.anomaly_zscore_mad import mahalanobis_distance, modified_zscore
from experiments.ml_engineering.bootstrap_ci import bootstrap_ci
from experiments.ml_engineering.calibration_brier import brier_score, reliability_diagram
from experiments.ml_engineering.categorical_encoders import OneHotEncoderNP, TargetEncoderNP
from experiments.ml_engineering.clustering_metrics import (
    davies_bouldin_score_np,
    silhouette_score_np,
)
from experiments.ml_engineering.dbscan_clustering import dbscan_fit_predict
from experiments.ml_engineering.decision_stump import fit_decision_stump, predict_stump
from experiments.ml_engineering.decision_tree import DecisionTreeBinary
from experiments.ml_engineering.elasticnet_solver import ElasticNetNP
from experiments.ml_engineering.gradient_boosting_reg import GradientBoostingStumpRegressor
from experiments.ml_engineering.grid_search_cv import grid_search_ridge_cv, kfold_indices
from experiments.ml_engineering.hierarchical_clustering import agglomerative_cluster
from experiments.ml_engineering.kmeans_clustering import KMeansPP
from experiments.ml_engineering.lasso_coordinate import LassoCoordinateDescent, soft_threshold
from experiments.ml_engineering.learning_curve import compute_learning_curve
from experiments.ml_engineering.linear_svm_sgd import LinearSVMSGD
from experiments.ml_engineering.missing_imputer import KNNImputerNP, SimpleImputerNP
from experiments.ml_engineering.model_card_builder import build_model_card, validate_model_card
from experiments.ml_engineering.pca_svd import PCASVD
from experiments.ml_engineering.perceptron_margin import PerceptronNP
from experiments.ml_engineering.permutation_importance import permutation_importance
from experiments.ml_engineering.polynomial_features import PolynomialFeatures2NP
from experiments.ml_engineering.pr_auc_threshold import pr_auc_score, tune_f1_threshold
from experiments.ml_engineering.random_forest import RandomForestBinary
from experiments.ml_engineering.softmax_multiclass import SoftmaxRegressionNP

ML_MODULES = [
    ("ML-006", "categorical_encoders"),
    ("ML-007", "polynomial_features"),
    ("ML-008", "missing_imputer"),
    ("ML-009", "pca_svd"),
    ("ML-010", "kmeans_clustering"),
    ("ML-011", "dbscan_clustering"),
    ("ML-012", "hierarchical_clustering"),
    ("ML-013", "decision_stump"),
    ("ML-014", "decision_tree"),
    ("ML-015", "random_forest"),
    ("ML-016", "adaboost_binary"),
    ("ML-017", "gradient_boosting_reg"),
    ("ML-018", "perceptron_margin"),
    ("ML-019", "softmax_multiclass"),
    ("ML-020", "linear_svm_sgd"),
    ("ML-021", "lasso_coordinate"),
    ("ML-022", "elasticnet_solver"),
    ("ML-023", "calibration_brier"),
    ("ML-024", "pr_auc_threshold"),
    ("ML-025", "learning_curve"),
    ("ML-026", "grid_search_cv"),
    ("ML-027", "bootstrap_ci"),
    ("ML-028", "permutation_importance"),
    ("ML-029", "anomaly_zscore_mad"),
    ("ML-030", "clustering_metrics"),
    ("ML-031", "model_card_builder"),
]

META_KEYS = {
    "id",
    "title",
    "category",
    "problem_statement",
    "explanation",
    "time_complexity",
    "space_complexity",
    "applications",
    "limitations",
    "example_input",
    "example_output",
}


@pytest.mark.parametrize(("task_id", "stem"), ML_MODULES)
def test_ml_module_contract_and_run_experiment(task_id: str, stem: str) -> None:
    path = Path("experiments/ml_engineering") / f"{stem}.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    meta_node = next(
        stmt.value
        for stmt in tree.body
        if isinstance(stmt, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "EXPERIMENT_META" for t in stmt.targets)
    )
    meta = ast.literal_eval(meta_node)
    assert set(meta.keys()) == META_KEYS
    assert meta["id"] == task_id
    assert meta["category"] == "ml_engineering"

    mod = importlib.import_module(f"experiments.ml_engineering.{stem}")
    res = mod.run_experiment()
    assert res["status"] == "ok"
    assert res["task_id"] == task_id


def test_categorical_encoders_handle_unseen_without_leakage() -> None:
    ohe = OneHotEncoderNP().fit(["a", "b"])
    assert np.allclose(ohe.transform(["a", "unknown"]), [[1.0, 0.0], [0.0, 0.0]])
    te = TargetEncoderNP(smoothing=5.0).fit(["a", "a", "b", "b"], np.array([0.0, 0.0, 1.0, 1.0]))
    assert te.transform(["unknown"])[0] == pytest.approx(0.5)


def test_polynomial_features_shape_and_values() -> None:
    poly = PolynomialFeatures2NP(include_bias=True)
    X = np.array([[2.0, 3.0]])
    out = poly.fit_transform(X)
    assert out.shape == (1, 6)
    assert np.allclose(out[0], [1.0, 2.0, 3.0, 4.0, 6.0, 9.0])


def test_missing_imputer_removes_nans_and_knn_beats_mean() -> None:
    rng = np.random.default_rng(1)
    z = rng.normal(size=(80, 1))
    truth = np.hstack([z, 2.0 * z])
    masked = truth.copy()
    mask = rng.random(masked.shape) < 0.2
    masked[mask] = np.nan
    m_imp = SimpleImputerNP("mean").fit(masked).transform(masked)
    k_imp = KNNImputerNP(k=3).fit(masked).transform(masked)
    assert np.isnan(m_imp).sum() == 0 and np.isnan(k_imp).sum() == 0
    assert np.mean(np.abs(k_imp[mask] - truth[mask])) < np.mean(np.abs(m_imp[mask] - truth[mask]))


def test_pca_svd_orthonormal_and_low_reconstruction_error() -> None:
    rng = np.random.default_rng(2)
    z = rng.normal(size=(100, 2))
    X = z @ np.array([[1.0, 2.0, -1.0], [0.5, -1.0, 2.0]])
    pca = PCASVD(n_components=2).fit(X)
    assert pca.components_ is not None and pca.explained_variance_ratio_ is not None
    assert np.allclose(pca.components_ @ pca.components_.T, np.eye(2), atol=1e-7)
    assert np.sum(pca.explained_variance_ratio_) == pytest.approx(1.0, abs=1e-7)
    assert np.allclose(pca.inverse_transform(pca.transform(X)), X, atol=1e-7)


def test_kmeans_clustering_recovers_separated_groups() -> None:
    X = np.vstack([np.zeros((10, 2)), np.full((10, 2), 10.0)])
    km = KMeansPP(k=2, seed=0).fit(X)
    assert km.labels_ is not None
    assert len(set(km.labels_[:10].tolist())) == 1
    assert len(set(km.labels_[10:].tolist())) == 1
    assert km.labels_[0] != km.labels_[10]


def test_dbscan_clustering_flags_isolated_noise() -> None:
    X = np.vstack([np.random.default_rng(4).normal(0.0, 0.2, size=(20, 2)), [[10.0, 10.0]]])
    labels = dbscan_fit_predict(X, eps=0.8, min_samples=4)
    assert labels[-1] == -1
    assert len(set(labels[:-1].tolist())) == 1


def test_hierarchical_clustering_single_and_complete() -> None:
    X = np.array([[0.0, 0.0], [0.1, 0.0], [5.0, 0.0], [5.1, 0.0]])
    for linkage in ("single", "complete"):
        labels, heights = agglomerative_cluster(X, n_clusters=2, linkage=linkage)
        assert labels[0] == labels[1]
        assert labels[2] == labels[3]
        assert labels[0] != labels[2]
        assert len(heights) == 2


def test_decision_stump_recovers_clean_threshold() -> None:
    X = np.array([[0.0, 5.0], [1.0, 5.0], [2.0, 5.0], [3.0, 5.0]])
    y = np.array([0, 0, 1, 1])
    for crit in ("gini", "entropy"):
        stump = fit_decision_stump(X, y, criterion=crit)
        assert stump["feature"] == 0
        assert stump["threshold"] == pytest.approx(1.5)
        assert np.array_equal(predict_stump(X, stump), y)


def test_decision_tree_solves_xor() -> None:
    rng = np.random.default_rng(5)
    X = rng.uniform(-1.0, 1.0, size=(120, 2))
    y = ((X[:, 0] * X[:, 1]) > 0.0).astype(int)
    tree = DecisionTreeBinary(max_depth=3, seed=5).fit(X, y)
    assert float(np.mean(tree.predict(X) == y)) >= 0.90


def test_random_forest_predicts_valid_probabilities() -> None:
    rng = np.random.default_rng(6)
    X = rng.normal(size=(80, 3))
    y = (X[:, 0] + X[:, 1] > 0.0).astype(int)
    rf = RandomForestBinary(n_estimators=11, max_depth=3, seed=6).fit(X, y)
    probs = rf.predict_proba(X)
    assert np.all((probs >= 0.0) & (probs <= 1.0))
    assert float(np.mean(rf.predict(X) == y)) >= 0.85


def test_adaboost_binary_beats_single_stump_on_circle() -> None:
    rng = np.random.default_rng(7)
    X = rng.normal(size=(160, 2))
    y = (np.sum(X**2, axis=1) < 1.2).astype(int)
    single = fit_decision_stump(X, y)
    ada = AdaBoostBinary(n_estimators=15).fit(X, y)
    assert float(np.mean(ada.predict(X) == y)) > float(np.mean(predict_stump(X, single) == y))


def test_gradient_boosting_reg_reduces_mse_monotonically() -> None:
    rng = np.random.default_rng(8)
    X = rng.uniform(-2.0, 2.0, size=(80, 1))
    y = X[:, 0] ** 2
    gb = GradientBoostingStumpRegressor(n_estimators=15, learning_rate=0.3).fit(X, y)
    assert gb.train_mse_history_[-1] < gb.train_mse_history_[0]
    assert all(
        gb.train_mse_history_[i] >= gb.train_mse_history_[i + 1] - 1e-12
        for i in range(len(gb.train_mse_history_) - 1)
    )


def test_perceptron_margin_converges_with_positive_margin() -> None:
    X = np.array([[-2.0, -2.0], [-1.0, -2.0], [2.0, 2.0], [1.0, 2.0]])
    y = np.array([0, 0, 1, 1])
    clf = PerceptronNP(max_epochs=20, seed=0).fit(X, y)
    assert clf.converged_ is True
    assert clf.geometric_margin(X, y) > 0.0


def test_softmax_multiclass_probabilities_sum_to_one() -> None:
    rng = np.random.default_rng(9)
    X = np.vstack([rng.normal([-2, 0], 0.4, (30, 2)), rng.normal([2, 0], 0.4, (30, 2)), rng.normal([0, 2], 0.4, (30, 2))])
    y = np.array([0] * 30 + [1] * 30 + [2] * 30)
    clf = SoftmaxRegressionNP(lr=0.25, epochs=250).fit(X, y)
    probs = clf.predict_proba(X)
    assert np.allclose(probs.sum(axis=1), 1.0, atol=1e-7)
    assert float(np.mean(clf.predict(X) == y)) >= 0.95


def test_linear_svm_sgd_separates_clusters() -> None:
    rng = np.random.default_rng(10)
    X = np.vstack([rng.normal([-2.0, -1.0], 0.5, (50, 2)), rng.normal([2.0, 1.0], 0.5, (50, 2))])
    y = np.array([0] * 50 + [1] * 50)
    svm = LinearSVMSGD(l2=0.05, lr=0.1, epochs=30, seed=10).fit(X, y)
    assert float(np.mean(svm.predict(X) == y)) >= 0.95
    assert svm.hinge_loss(X, y) < 0.25


def test_lasso_coordinate_produces_exact_zeros() -> None:
    assert soft_threshold(2.0, 0.5) == 1.5
    assert soft_threshold(0.3, 0.5) == 0.0
    rng = np.random.default_rng(11)
    X = rng.normal(size=(150, 5))
    y = 3.0 * X[:, 0] + rng.normal(scale=0.1, size=150)
    model = LassoCoordinateDescent(alpha=0.5).fit(X, y)
    assert model.coef_ is not None
    assert abs(model.coef_[0]) > 2.0
    assert np.allclose(model.coef_[1:], 0.0, atol=1e-5)


def test_elasticnet_solver_groups_correlated_predictors() -> None:
    rng = np.random.default_rng(12)
    z = rng.normal(size=(150, 1))
    X = np.hstack([z + 0.02 * rng.normal(size=(150, 2)), rng.normal(size=(150, 3))])
    y = 2.0 * X[:, 0] + 2.0 * X[:, 1]
    model = ElasticNetNP(alpha=0.3, l1_ratio=0.5).fit(X, y)
    assert model.coef_ is not None
    assert model.coef_[0] > 1.0 and model.coef_[1] > 1.0
    assert abs(model.coef_[0] - model.coef_[1]) < 0.35


def test_calibration_brier_bounds_and_ece() -> None:
    y = np.array([0, 0, 1, 1])
    assert brier_score(y, y.astype(float)) == 0.0
    bins, ece = reliability_diagram(y, np.array([0.05, 0.05, 0.95, 0.95]), n_bins=10)
    assert len(bins) == 2
    assert ece == pytest.approx(0.05, abs=1e-6)


def test_pr_auc_threshold_perfect_ranking() -> None:
    y = np.array([0, 0, 1, 1])
    scores = np.array([0.1, 0.2, 0.8, 0.9])
    assert pr_auc_score(y, scores) == pytest.approx(1.0)
    tuned = tune_f1_threshold(y, scores)
    assert tuned["best_f1"] == pytest.approx(1.0)


def test_learning_curve_improves_with_more_samples() -> None:
    rng = np.random.default_rng(13)
    X = rng.normal(size=(120, 4))
    y = X @ np.array([1.0, -2.0, 0.5, 1.5]) + rng.normal(scale=0.3, size=120)
    curve = compute_learning_curve(X[:80], y[:80], X[80:], y[80:], [5, 40, 80], alpha=0.1)
    assert curve[-1]["val_mse"] < curve[0]["val_mse"]


def test_grid_search_cv_disjoint_folds_and_sorted_board() -> None:
    splits = kfold_indices(20, k=5, seed=0)
    val_union = np.concatenate([va for _, va in splits])
    assert sorted(val_union.tolist()) == list(range(20))
    rng = np.random.default_rng(14)
    X = rng.normal(size=(100, 4))
    y = X @ np.array([2.0, 0.0, -1.0, 0.5]) + rng.normal(scale=0.5, size=100)
    board = grid_search_ridge_cv(X, y, {"alpha": [0.1, 1.0, 10.0]}, k=4, seed=14)
    assert board[0]["mean_rmse"] <= board[1]["mean_rmse"] <= board[2]["mean_rmse"]


def test_bootstrap_ci_deterministic_and_ordered() -> None:
    data = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0])
    c1 = bootstrap_ci(data, n_resamples=300, seed=42)
    c2 = bootstrap_ci(data, n_resamples=300, seed=42)
    assert c1 == c2
    assert c1["lower"] <= c1["point"] <= c1["upper"]


def test_permutation_importance_ranks_signal_above_noise() -> None:
    rng = np.random.default_rng(15)
    X = rng.normal(size=(120, 3))
    y = 5.0 * X[:, 1]
    w = np.array([0.0, 5.0, 0.0])
    ranked = permutation_importance(
        predict_fn=lambda m: m @ w,
        score_fn=lambda yt, yp: -float(np.mean((yt - yp) ** 2)),
        X=X,
        y=y,
        n_repeats=10,
        seed=15,
    )
    assert ranked[0]["feature"] == 1
    assert ranked[1]["importance_mean"] == 0.0


def test_anomaly_zscore_mad_flags_outliers_and_guards_constant() -> None:
    assert np.all(modified_zscore(np.ones(5)) == 0.0)
    z = modified_zscore(np.array([1.0, 1.1, 0.9, 1.0, 1.2, 50.0]))
    assert abs(z[-1]) > 10.0
    rng = np.random.default_rng(16)
    u = rng.normal(size=100)
    X = np.vstack([np.column_stack([u, u + 0.1 * rng.normal(size=100)]), [[2.0, -2.0]]])
    assert int(np.argmax(mahalanobis_distance(X))) == 100


def test_clustering_metrics_rank_true_above_random() -> None:
    rng = np.random.default_rng(7)
    X = np.vstack([rng.normal(0.0, 0.35, size=(12, 2)), rng.normal(6.0, 0.35, size=(12, 2))])
    good = np.array([0] * 12 + [1] * 12)
    bad = np.array([0, 1] * 12)
    assert silhouette_score_np(X, good) > silhouette_score_np(X, bad)
    assert davies_bouldin_score_np(X, good) < davies_bouldin_score_np(X, bad)


def test_model_card_builder_validates_and_catches_missing() -> None:
    card = build_model_card(
        name="m",
        version="1.0",
        owner="team",
        task_type="binary",
        intended_uses=["demo"],
        out_of_scope_uses=["none"],
        metrics={"f1": 0.8},
        slice_metrics={"a": {"f1": 0.8}, "b": {"f1": 0.7}},
        limitations=["lim"],
        ethical_notes=["note"],
    )
    audit = validate_model_card(card)
    assert audit["valid"] is True
    assert audit["max_slice_f1_gap"] == pytest.approx(0.1)
    del card["limitations"]
    assert validate_model_card(card)["valid"] is False
