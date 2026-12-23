"""ElasticNet (L1 + L2) linear regression solved via coordinate descent."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json
from experiments.ml_engineering.lasso_coordinate import soft_threshold

EXPERIMENT_META = {
    "id": "ML-022",
    "title": "ElasticNet L1+L2 Coordinate Solver",
    "category": "ml_engineering",
    "problem_statement": (
        "Combine L1 sparsity and L2 grouping stability so correlated relevant features "
        "share weights smoothly while uninformative features shrink to exact zero."
    ),
    "explanation": (
        "Minimizes MSE / (2n) + alpha * l1_ratio * ||w||_1 + 0.5 * alpha * (1 - l1_ratio) * ||w||_2^2. "
        "Each coordinate applies soft-thresholding divided by ||x_j||^2 + n * alpha * (1 - l1_ratio)."
    ),
    "time_complexity": "O(iters * n * d)",
    "space_complexity": "O(n + d) residual and weight vectors",
    "applications": [
        "Regularized regression under strong multicollinearity",
        "High-dimensional genomics and econometrics panels",
        "Interpolating smoothly between Ridge (l1_ratio=0) and Lasso (l1_ratio=1)",
    ],
    "limitations": [
        "Introduces two coupled hyperparameters (alpha, l1_ratio) requiring CV tuning.",
        "Features must be on comparable scales prior to fitting.",
    ],
    "example_input": "200x8 matrix with a correlated pair (x0 ~ x1) plus noise columns",
    "example_output": "Both correlated predictors retained while noise weights shrink to zero",
}


class ElasticNetNP:
    def __init__(
        self,
        alpha: float = 0.25,
        l1_ratio: float = 0.5,
        max_iter: int = 300,
        tol: float = 1e-6,
    ) -> None:
        self.alpha = alpha
        self.l1_ratio = l1_ratio
        self.max_iter = max_iter
        self.tol = tol
        self.coef_: np.ndarray | None = None
        self.intercept_: float = 0.0
        self.n_iter_: int = 0

    def fit(self, X: np.ndarray, y: np.ndarray) -> ElasticNetNP:
        arr = np.asarray(X, dtype=float)
        target = np.asarray(y, dtype=float)
        n, d = arr.shape
        x_mean = arr.mean(axis=0)
        y_mean = float(target.mean())
        xc = arr - x_mean
        yc = target - y_mean
        l1_pen = n * self.alpha * self.l1_ratio
        l2_pen = n * self.alpha * (1.0 - self.l1_ratio)
        col_norm_sq = np.sum(xc * xc, axis=0)
        w = np.zeros(d, dtype=float)
        resid = yc.copy()

        for it in range(1, self.max_iter + 1):
            max_delta = 0.0
            for j in range(d):
                denom = float(col_norm_sq[j]) + l2_pen
                if denom == 0.0:
                    continue
                old_wj = w[j]
                resid += xc[:, j] * old_wj
                rho = float(xc[:, j] @ resid)
                new_wj = soft_threshold(rho, l1_pen) / denom
                w[j] = new_wj
                resid -= xc[:, j] * new_wj
                max_delta = max(max_delta, abs(new_wj - old_wj))
            self.n_iter_ = it
            if max_delta < self.tol:
                break

        self.coef_ = w
        self.intercept_ = y_mean - float(x_mean @ w)
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        assert self.coef_ is not None
        return np.asarray(np.asarray(X, dtype=float) @ self.coef_ + self.intercept_, dtype=float)


def run_experiment() -> dict:
    rng = np.random.default_rng(22)
    z = rng.normal(size=(200, 1))
    x_corr = z + 0.05 * rng.normal(size=(200, 2))
    x_noise = rng.normal(size=(200, 6))
    X = np.hstack([x_corr, x_noise])
    y = 1.5 + 2.0 * x_corr[:, 0] + 2.0 * x_corr[:, 1] + rng.normal(scale=0.3, size=200)
    model = ElasticNetNP(alpha=0.25, l1_ratio=0.5).fit(X[:150], y[:150])
    assert model.coef_ is not None
    y_hat = model.predict(X[150:])
    r2 = 1.0 - float(np.sum((y[150:] - y_hat) ** 2) / np.sum((y[150:] - y[150:].mean()) ** 2))
    return build_result(
        task_id="ML-022",
        title=str(EXPERIMENT_META["title"]),
        parameters={"samples": 200, "features": 8, "alpha": 0.25, "l1_ratio": 0.5},
        metrics={
            "corr_pair_coefs": [round(float(model.coef_[0]), 4), round(float(model.coef_[1]), 4)],
            "noise_max_abs_coef": round(float(np.max(np.abs(model.coef_[2:]))), 4),
            "test_r2": round(r2, 4),
        },
        observations=[
            "Both correlated predictors retained balanced positive weights due to the L2 grouping term.",
            f"Noise coordinates shrank tightly while maintaining holdout R^2={r2:.4f}.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
