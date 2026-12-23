"""Binary classifiers in pure NumPy: Logistic Regression, Gaussian Naive Bayes, and k-NN."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json
from experiments.ml_engineering.preprocessing import StandardScalerNP, stratified_train_test_split

EXPERIMENT_META = {
    "id": "ML-003",
    "title": "Binary Classification Algorithms",
    "category": "ml_engineering",
    "problem_statement": (
        "Implement three distinct classifier families—linear discriminative (Logistic Regression), "
        "probabilistic generative (Gaussian Naive Bayes), and instance-based (k-NN)—purely in NumPy."
    ),
    "explanation": (
        "Logistic regression optimizes L2-regularized binary cross-entropy with clipped "
        "sigmoid for numerical stability. Gaussian NB models per-class feature likelihoods "
        "independently in log-space. k-NN uses vectorized Euclidean distances."
    ),
    "time_complexity": "LogReg O(epochs*n*d); GaussianNB O(n*d); k-NN predict O(m*n*d)",
    "space_complexity": "LogReg/GNB O(d); k-NN stores full training matrix O(n*d)",
    "applications": [
        "Baseline anomaly/churn/spam binary classification",
        "Interpretable calibrated probability scoring",
        "Comparing bias-variance behavior across model families",
    ],
    "limitations": [
        "Gaussian NB assumes conditional feature independence.",
        "Brute-force k-NN scales poorly to large training sets without KD-trees/ANN.",
    ],
    "example_input": "300 synthetic 2-class samples with 4 numeric features",
    "example_output": "accuracy > 0.90 across all 3 classifiers",
}


class LogisticRegressionNP:
    def __init__(self, lr: float = 0.15, epochs: int = 400, l2: float = 0.1) -> None:
        self.lr = lr
        self.epochs = epochs
        self.l2 = l2
        self.w_: np.ndarray | None = None
        self.b_: float = 0.0

    @staticmethod
    def _sigmoid(z: np.ndarray) -> np.ndarray:
        return np.asarray(1.0 / (1.0 + np.exp(-np.clip(z, -35.0, 35.0))), dtype=float)

    def fit(self, X: np.ndarray, y: np.ndarray) -> LogisticRegressionNP:
        n, d = X.shape
        w = np.zeros(d)
        b = 0.0
        for _ in range(self.epochs):
            probs = self._sigmoid(X @ w + b)
            err = probs - y
            w -= self.lr * ((X.T @ err) / n + (self.l2 / n) * w)
            b -= self.lr * float(np.mean(err))
        self.w_ = w
        self.b_ = b
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        assert self.w_ is not None
        return self._sigmoid(X @ self.w_ + self.b_)

    def predict(self, X: np.ndarray, threshold: float = 0.5) -> np.ndarray:
        return (self.predict_proba(X) >= threshold).astype(int)


class GaussianNaiveBayesNP:
    def __init__(self, var_smoothing: float = 1e-6) -> None:
        self.var_smoothing = var_smoothing
        self.classes_: np.ndarray | None = None
        self.means_: np.ndarray | None = None
        self.vars_: np.ndarray | None = None
        self.log_priors_: np.ndarray | None = None

    def fit(self, X: np.ndarray, y: np.ndarray) -> GaussianNaiveBayesNP:
        self.classes_ = np.unique(y)
        means = []
        vars_ = []
        priors = []
        for cls in self.classes_:
            subset = X[y == cls]
            means.append(subset.mean(axis=0))
            vars_.append(subset.var(axis=0) + self.var_smoothing)
            priors.append(len(subset) / len(X))
        self.means_ = np.vstack(means)
        self.vars_ = np.vstack(vars_)
        self.log_priors_ = np.log(np.array(priors))
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        assert self.means_ is not None and self.vars_ is not None and self.log_priors_ is not None
        log_posts = []
        for idx in range(len(self.log_priors_)):
            log_lik = -0.5 * np.sum(
                np.log(2.0 * np.pi * self.vars_[idx]) + ((X - self.means_[idx]) ** 2) / self.vars_[idx],
                axis=1,
            )
            log_posts.append(self.log_priors_[idx] + log_lik)
        mat = np.column_stack(log_posts)
        mat -= mat.max(axis=1, keepdims=True)
        probs = np.exp(mat)
        probs /= probs.sum(axis=1, keepdims=True)
        return np.asarray(probs[:, 1] if probs.shape[1] > 1 else probs[:, 0], dtype=float)

    def predict(self, X: np.ndarray) -> np.ndarray:
        assert self.classes_ is not None
        return (self.predict_proba(X) >= 0.5).astype(int)


class KNNClassifierNP:
    def __init__(self, k: int = 5) -> None:
        self.k = k
        self.X_train_: np.ndarray | None = None
        self.y_train_: np.ndarray | None = None

    def fit(self, X: np.ndarray, y: np.ndarray) -> KNNClassifierNP:
        self.X_train_ = X.copy()
        self.y_train_ = y.copy()
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        assert self.X_train_ is not None and self.y_train_ is not None
        dists = np.linalg.norm(X[:, None, :] - self.X_train_[None, :, :], axis=2)
        nn_idx = np.argsort(dists, axis=1)[:, : self.k]
        return np.asarray(np.mean(self.y_train_[nn_idx], axis=1), dtype=float)

    def predict(self, X: np.ndarray) -> np.ndarray:
        return (self.predict_proba(X) >= 0.5).astype(int)


def generate_binary_dataset(n: int = 300, seed: int = 7) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    n0 = n // 2
    n1 = n - n0
    c0 = rng.normal(loc=[-1.1, -0.8, 0.2, 0.0], scale=[1.0, 1.1, 1.0, 1.2], size=(n0, 4))
    c1 = rng.normal(loc=[1.1, 0.9, -0.3, 0.2], scale=[1.0, 1.1, 1.0, 1.2], size=(n1, 4))
    X = np.vstack([c0, c1])
    y = np.array([0] * n0 + [1] * n1)
    return X, y


def run_experiment() -> dict:
    X, y = generate_binary_dataset(300, seed=7)
    X_tr, X_te, y_tr, y_te = stratified_train_test_split(X, y, test_size=0.25, seed=7)
    scaler = StandardScalerNP()
    X_tr_s = scaler.fit_transform(X_tr)
    X_te_s = scaler.transform(X_te)

    lr_acc = float(np.mean(LogisticRegressionNP().fit(X_tr_s, y_tr).predict(X_te_s) == y_te))
    nb_acc = float(np.mean(GaussianNaiveBayesNP().fit(X_tr_s, y_tr).predict(X_te_s) == y_te))
    knn_acc = float(np.mean(KNNClassifierNP(k=7).fit(X_tr_s, y_tr).predict(X_te_s) == y_te))

    return build_result(
        task_id="ML-003",
        title=str(EXPERIMENT_META["title"]),
        parameters={"samples": 300, "features": 4, "test_size": 0.25, "knn_k": 7},
        metrics={
            "logistic_regression_accuracy": round(lr_acc, 4),
            "gaussian_nb_accuracy": round(nb_acc, 4),
            "knn_accuracy": round(knn_acc, 4),
        },
        observations=[
            "All three classifier families exceeded random baselines cleanly on the standardized holdout split.",
            "Vectorized distance matrix computation evaluated k-NN predictions without Python inner loops.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
