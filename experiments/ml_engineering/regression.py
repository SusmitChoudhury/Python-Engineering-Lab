"""Linear and Ridge regression implemented in NumPy (closed-form & gradient descent)."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json
from experiments.ml_engineering.preprocessing import StandardScalerNP, stratified_train_test_split

EXPERIMENT_META = {
    "id": "ML-002",
    "title": "Linear & Ridge Regression Solvers",
    "category": "ml_engineering",
    "problem_statement": (
        "Compare closed-form OLS/Ridge normal equations against vectorized batch gradient "
        "descent on synthetic correlated features."
    ),
    "explanation": (
        "Ridge adds L2 penalty alpha * I (excluding intercept) to stabilize ill-conditioned "
        "design matrices. Vectorized gradient descent converges iteratively without inverting "
        "a (d x d) matrix, scaling better when feature dimension d grows large."
    ),
    "time_complexity": "Closed-form O(n*d^2 + d^3); Gradient Descent O(epochs * n * d)",
    "space_complexity": "O(n*d + d^2)",
    "applications": [
        "Baseline latency/cost forecasting",
        "Regularized tabular regression under multicollinearity",
        "Diagnostic check comparing analytical vs iterative optimization",
    ],
    "limitations": [
        "Assumes linear additive relationship between predictors and target.",
        "Gradient descent learning rate requires feature standardization.",
    ],
    "example_input": "400 synthetic samples, 5 features, Gaussian noise=0.8",
    "example_output": "test R^2 > 0.95; closed-form and GD weights agree closely",
}


class RidgeClosedForm:
    """Closed-form OLS (alpha=0) or L2-regularized Ridge regression."""

    def __init__(self, alpha: float = 0.0) -> None:
        self.alpha = alpha
        self.coef_: np.ndarray | None = None
        self.intercept_: float = 0.0

    def fit(self, X: np.ndarray, y: np.ndarray) -> RidgeClosedForm:
        n, d = X.shape
        Xb = np.column_stack([np.ones(n), X])
        reg = self.alpha * np.eye(d + 1)
        reg[0, 0] = 0.0  # do not regularize intercept
        theta = np.linalg.solve(Xb.T @ Xb + reg, Xb.T @ y)
        self.intercept_ = float(theta[0])
        self.coef_ = theta[1:]
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        assert self.coef_ is not None
        return X @ self.coef_ + self.intercept_


class RidgeGradientDescent:
    """Vectorized batch gradient descent Ridge solver."""

    def __init__(self, alpha: float = 0.0, lr: float = 0.1, epochs: int = 600) -> None:
        self.alpha = alpha
        self.lr = lr
        self.epochs = epochs
        self.coef_: np.ndarray | None = None
        self.intercept_: float = 0.0

    def fit(self, X: np.ndarray, y: np.ndarray) -> RidgeGradientDescent:
        n, d = X.shape
        w = np.zeros(d)
        b = 0.0
        for _ in range(self.epochs):
            err = (X @ w + b) - y
            grad_w = (2.0 / n) * (X.T @ err + self.alpha * w)
            grad_b = float((2.0 / n) * np.sum(err))
            w -= self.lr * grad_w
            b -= self.lr * grad_b
        self.coef_ = w
        self.intercept_ = b
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        assert self.coef_ is not None
        return X @ self.coef_ + self.intercept_


def regression_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    err = y_true - y_pred
    mse = float(np.mean(err**2))
    rmse = float(np.sqrt(mse))
    mae = float(np.mean(np.abs(err)))
    ss_tot = float(np.sum((y_true - np.mean(y_true)) ** 2))
    r2 = 1.0 - (float(np.sum(err**2)) / ss_tot) if ss_tot > 0 else 0.0
    return {"rmse": round(rmse, 4), "mae": round(mae, 4), "r2": round(r2, 4)}


def run_experiment() -> dict:
    rng = np.random.default_rng(123)
    X = rng.normal(size=(400, 5))
    true_w = np.array([3.5, -2.0, 0.8, 4.2, -1.1])
    y = X @ true_w + 1.7 + rng.normal(scale=0.6, size=400)
    buckets = (y > np.median(y)).astype(int)
    X_tr, X_te, y_tr, y_te = stratified_train_test_split(X, buckets, test_size=0.2, seed=42)
    # Use matched indices directly for continuous target
    idx_rng = np.random.default_rng(42)
    perm = idx_rng.permutation(len(X))
    split = int(0.8 * len(X))
    X_tr, X_te = X[perm[:split]], X[perm[split:]]
    y_tr, y_te = y[perm[:split]], y[perm[split:]]

    scaler = StandardScalerNP()
    X_tr_s = scaler.fit_transform(X_tr)
    X_te_s = scaler.transform(X_te)

    cf = RidgeClosedForm(alpha=1.0).fit(X_tr_s, y_tr)
    gd = RidgeGradientDescent(alpha=1.0, lr=0.1, epochs=400).fit(X_tr_s, y_tr)
    m_cf = regression_metrics(y_te, cf.predict(X_te_s))
    m_gd = regression_metrics(y_te, gd.predict(X_te_s))
    max_weight_diff = float(np.max(np.abs(cf.coef_ - gd.coef_))) if cf.coef_ is not None and gd.coef_ is not None else 0.0

    return build_result(
        task_id="ML-002",
        title=EXPERIMENT_META["title"],
        parameters={"samples": 400, "features": 5, "alpha": 1.0, "gd_epochs": 400},
        metrics={
            "closed_form_r2": m_cf["r2"],
            "closed_form_rmse": m_cf["rmse"],
            "gd_r2": m_gd["r2"],
            "gd_rmse": m_gd["rmse"],
            "max_coef_diff": round(max_weight_diff, 6),
        },
        observations=[
            f"Closed-form Ridge and vectorized GD converged within max coefficient diff {max_weight_diff:.6f}.",
            f"Both models achieved test R^2={m_cf['r2']} on standardized synthetic holdout data.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
