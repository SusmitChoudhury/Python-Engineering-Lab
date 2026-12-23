"""L1-regularized Lasso linear regression solved via coordinate descent."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "ML-021",
    "title": "Lasso L1 Coordinate Descent",
    "category": "ml_engineering",
    "problem_statement": (
        "Recover sparse linear regression weights by minimizing squared error plus an "
        "L1 penalty alpha * ||w||_1 that drives irrelevant feature coefficients to exact zero."
    ),
    "explanation": (
        "Centers X and y to decouple the intercept, then cycles over coordinates applying "
        "the exact soft-thresholding operator S(rho, n * alpha) / ||x_j||^2 until maximum "
        "coefficient change falls below tolerance."
    ),
    "time_complexity": "O(iters * n * d)",
    "space_complexity": "O(n + d) residual and coefficient vectors",
    "applications": [
        "Embedded feature selection in high-dimensional tabular data",
        "Sparse signal and biomarker recovery",
        "Interpretable parsimonious forecasting models",
    ],
    "limitations": [
        "Randomly picks one feature from tightly correlated groups (use ElasticNet to group them).",
        "Requires standardized features so the L1 penalty treats coordinates equally.",
    ],
    "example_input": "200x10 dataset with only 3 nonzero true coefficients",
    "example_output": "Exact zeros on irrelevant weights and high test R^2",
}


def soft_threshold(rho: float, thresh: float) -> float:
    if rho > thresh:
        return rho - thresh
    if rho < -thresh:
        return rho + thresh
    return 0.0


class LassoCoordinateDescent:
    def __init__(self, alpha: float = 0.25, max_iter: int = 300, tol: float = 1e-6) -> None:
        self.alpha = alpha
        self.max_iter = max_iter
        self.tol = tol
        self.coef_: np.ndarray | None = None
        self.intercept_: float = 0.0
        self.n_iter_: int = 0

    def fit(self, X: np.ndarray, y: np.ndarray) -> LassoCoordinateDescent:
        arr = np.asarray(X, dtype=float)
        target = np.asarray(y, dtype=float)
        n, d = arr.shape
        x_mean = arr.mean(axis=0)
        y_mean = float(target.mean())
        xc = arr - x_mean
        yc = target - y_mean
        col_norm_sq = np.sum(xc * xc, axis=0)
        w = np.zeros(d, dtype=float)
        resid = yc.copy()

        for it in range(1, self.max_iter + 1):
            max_delta = 0.0
            for j in range(d):
                if col_norm_sq[j] == 0.0:
                    continue
                old_wj = w[j]
                resid += xc[:, j] * old_wj
                rho = float(xc[:, j] @ resid)
                new_wj = soft_threshold(rho, n * self.alpha) / float(col_norm_sq[j])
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
    rng = np.random.default_rng(21)
    X = rng.normal(size=(200, 10))
    true_w = np.array([3.0, -2.0, 1.5, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])
    y = 4.0 + X @ true_w + rng.normal(scale=0.35, size=200)
    model = LassoCoordinateDescent(alpha=0.2, max_iter=300).fit(X[:150], y[:150])
    assert model.coef_ is not None
    y_hat = model.predict(X[150:])
    r2 = 1.0 - float(np.sum((y[150:] - y_hat) ** 2) / np.sum((y[150:] - y[150:].mean()) ** 2))
    nonzero = int(np.sum(np.abs(model.coef_) > 1e-6))
    return build_result(
        task_id="ML-021",
        title=str(EXPERIMENT_META["title"]),
        parameters={"samples": 200, "features": 10, "alpha": 0.2},
        metrics={
            "nonzero_coefs": nonzero,
            "zero_coefs": 10 - nonzero,
            "n_iter": model.n_iter_,
            "test_r2": round(r2, 4),
        },
        observations=[
            f"Recovered sparse support with {nonzero}/10 active coefficients and test R^2={r2:.4f}.",
            "Soft-thresholding set noisy irrelevant coordinates to exact zero.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
