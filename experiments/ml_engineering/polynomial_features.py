"""Degree-2 polynomial and pairwise interaction feature expander."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "ML-007",
    "title": "Degree-2 Polynomial Feature Expander",
    "category": "ml_engineering",
    "problem_statement": (
        "Expand linear feature matrices with squared and pairwise interaction terms "
        "(x_i * x_j for i <= j) so linear models can fit quadratic and XOR-like surfaces."
    ),
    "explanation": (
        "Generates original features, optionally a bias column of ones, and all upper-"
        "triangular quadratic products x_i * x_j in deterministic column order. For d "
        "inputs, outputs 1 + d + d*(d+1)/2 columns (or d + d*(d+1)/2 without bias)."
    ),
    "time_complexity": "O(n * d^2)",
    "space_complexity": "O(n * d^2) expanded design matrix",
    "applications": [
        "Polynomial ridge regression for curved responses",
        "Modeling pairwise feature synergies in tabular CTR/pricing tasks",
        "Kernel approximation for small feature dimensions",
    ],
    "limitations": [
        "Feature count grows quadratically with d and can cause collinearity or overfitting.",
        "Should be paired with standardization and L2 regularization.",
    ],
    "example_input": "120 synthetic 2D samples with quadratic target y = x0^2 + 2*x0*x1 - x1^2",
    "example_output": "Expanded 6-column matrix lifting linear R^2 near 1.0",
}


class PolynomialFeatures2NP:
    def __init__(self, include_bias: bool = True, interaction_only: bool = False) -> None:
        self.include_bias = include_bias
        self.interaction_only = interaction_only
        self.n_input_features_: int = 0
        self.feature_names_: list[str] = []

    def fit(self, X: np.ndarray, names: list[str] | None = None) -> PolynomialFeatures2NP:
        arr = np.asarray(X, dtype=float)
        d = arr.shape[1]
        self.n_input_features_ = d
        base = names if names is not None else [f"x{i}" for i in range(d)]
        out_names: list[str] = []
        if self.include_bias:
            out_names.append("1")
        out_names.extend(base)
        for i in range(d):
            start_j = i + 1 if self.interaction_only else i
            for j in range(start_j, d):
                out_names.append(f"{base[i]}^2" if i == j else f"{base[i]}*{base[j]}")
        self.feature_names_ = out_names
        return self

    def transform(self, X: np.ndarray) -> np.ndarray:
        arr = np.asarray(X, dtype=float)
        n, d = arr.shape
        if d != self.n_input_features_:
            raise ValueError(f"Expected {self.n_input_features_} features, got {d}")
        cols: list[np.ndarray] = []
        if self.include_bias:
            cols.append(np.ones((n, 1), dtype=float))
        cols.append(arr)
        for i in range(d):
            start_j = i + 1 if self.interaction_only else i
            for j in range(start_j, d):
                cols.append((arr[:, i] * arr[:, j])[:, None])
        return np.hstack(cols)

    def fit_transform(self, X: np.ndarray, names: list[str] | None = None) -> np.ndarray:
        return self.fit(X, names).transform(X)


def run_experiment() -> dict:
    rng = np.random.default_rng(7)
    X = rng.normal(size=(120, 2))
    y = 1.0 + 1.5 * X[:, 0] ** 2 - 2.0 * X[:, 0] * X[:, 1] + 0.8 * X[:, 1] ** 2
    lin_design = np.column_stack([np.ones(len(X)), X])
    w_lin, *_ = np.linalg.lstsq(lin_design, y, rcond=None)
    y_lin = lin_design @ w_lin
    r2_lin = 1.0 - float(np.sum((y - y_lin) ** 2) / np.sum((y - y.mean()) ** 2))

    poly = PolynomialFeatures2NP(include_bias=True)
    Xp = poly.fit_transform(X)
    w_poly, *_ = np.linalg.lstsq(Xp, y, rcond=None)
    y_poly = Xp @ w_poly
    r2_poly = 1.0 - float(np.sum((y - y_poly) ** 2) / np.sum((y - y.mean()) ** 2))
    return build_result(
        task_id="ML-007",
        title=str(EXPERIMENT_META["title"]),
        parameters={"samples": len(X), "input_features": 2, "degree": 2},
        metrics={
            "expanded_features": Xp.shape[1],
            "feature_names": poly.feature_names_,
            "linear_r2": round(r2_lin, 4),
            "poly_r2": round(r2_poly, 4),
        },
        observations=[
            f"Degree-2 expansion lifted least-squares R^2 from {r2_lin:.4f} to {r2_poly:.4f}.",
            "Output column order matches bias, linear terms, and upper-triangular products.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
