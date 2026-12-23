"""Residual gradient boosting regressor using regression stumps in pure NumPy."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "ML-017",
    "title": "Gradient Boosting Stump Regressor",
    "category": "ml_engineering",
    "problem_statement": (
        "Fit a smooth non-linear regression curve by sequentially adding scaled "
        "regression stumps trained on the negative gradient (residuals) of MSE loss."
    ),
    "explanation": (
        "Initializes predictions with mean(y). Each boosting iteration computes residual "
        "r = y - y_hat, finds the single axis-aligned split minimizing residual SSE, and "
        "adds learning_rate * stump(x) to the ensemble prediction."
    ),
    "time_complexity": "O(T * d * n log n) across T boosting stages",
    "space_complexity": "O(T + n) stored weak learners",
    "applications": [
        "Non-linear tabular regression without feature scaling",
        "Demonstrating additive functional gradient descent",
        "Monotonic baseline error reduction tracking",
    ],
    "limitations": [
        "Regression stumps capture additive effects only, not multi-feature interactions.",
        "Extrapolates as a constant outside the training feature domain.",
    ],
    "example_input": "160 noisy sinusoidal 1D samples",
    "example_output": "Training MSE drops monotonically across 35 boosting iterations",
}


def _fit_reg_stump(X: np.ndarray, residual: np.ndarray) -> dict[str, float | int]:
    n, d = X.shape
    total_sum = float(np.sum(residual))
    best_sse = np.inf
    best: dict[str, float | int] = {"feature": 0, "threshold": 0.0, "left": 0.0, "right": 0.0}
    for feat in range(d):
        order = np.argsort(X[:, feat])
        vals = X[order, feat]
        rs = residual[order]
        distinct = vals[:-1] != vals[1:]
        if not np.any(distinct):
            continue
        lc = np.arange(1, n, dtype=float)[distinct]
        rc = n - lc
        lsum = np.cumsum(rs)[:-1][distinct]
        rsum = total_sum - lsum
        score = (lsum * lsum) / lc + (rsum * rsum) / rc
        sse = float(np.sum(rs * rs)) - score
        idx = int(np.argmin(sse))
        if float(sse[idx]) < best_sse:
            pos = int(np.where(distinct)[0][idx])
            best_sse = float(sse[idx])
            best = {
                "feature": feat,
                "threshold": float(0.5 * (vals[pos] + vals[pos + 1])),
                "left": float(lsum[idx] / lc[idx]),
                "right": float(rsum[idx] / rc[idx]),
            }
    return best


class GradientBoostingStumpRegressor:
    def __init__(self, n_estimators: int = 35, learning_rate: float = 0.2) -> None:
        self.n_estimators = n_estimators
        self.learning_rate = learning_rate
        self.init_val_: float = 0.0
        self.stumps_: list[dict[str, float | int]] = []
        self.train_mse_history_: list[float] = []

    def fit(self, X: np.ndarray, y: np.ndarray) -> GradientBoostingStumpRegressor:
        arr = np.asarray(X, dtype=float)
        target = np.asarray(y, dtype=float)
        self.init_val_ = float(np.mean(target))
        pred = np.full_like(target, self.init_val_)
        self.stumps_ = []
        self.train_mse_history_ = []
        for _ in range(self.n_estimators):
            resid = target - pred
            stump = _fit_reg_stump(arr, resid)
            mask = arr[:, int(stump["feature"])] <= float(stump["threshold"])
            step = np.where(mask, float(stump["left"]), float(stump["right"]))
            pred += self.learning_rate * step
            self.stumps_.append(stump)
            self.train_mse_history_.append(float(np.mean((target - pred) ** 2)))
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        arr = np.asarray(X, dtype=float)
        pred = np.full(len(arr), self.init_val_, dtype=float)
        for stump in self.stumps_:
            mask = arr[:, int(stump["feature"])] <= float(stump["threshold"])
            pred += self.learning_rate * np.where(mask, float(stump["left"]), float(stump["right"]))
        return pred


def run_experiment() -> dict:
    rng = np.random.default_rng(17)
    x = rng.uniform(-3.0, 3.0, size=(160, 1))
    y = np.sin(x[:, 0]) + 0.1 * rng.normal(size=160)
    gb = GradientBoostingStumpRegressor(n_estimators=35, learning_rate=0.25).fit(x, y)
    r2 = 1.0 - float(np.sum((y - gb.predict(x)) ** 2) / np.sum((y - y.mean()) ** 2))
    monotone = all(
        gb.train_mse_history_[i] >= gb.train_mse_history_[i + 1] - 1e-12
        for i in range(len(gb.train_mse_history_) - 1)
    )
    return build_result(
        task_id="ML-017",
        title=str(EXPERIMENT_META["title"]),
        parameters={"samples": len(x), "n_estimators": 35, "learning_rate": 0.25},
        metrics={
            "initial_mse": round(gb.train_mse_history_[0], 4),
            "final_mse": round(gb.train_mse_history_[-1], 4),
            "r2": round(r2, 4),
            "monotone_mse_drop": monotone,
        },
        observations=[
            f"MSE fell monotonically from {gb.train_mse_history_[0]:.4f} to {gb.train_mse_history_[-1]:.4f}.",
            f"Additive residual stumps approximated sin(x) with R^2={r2:.4f}.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
