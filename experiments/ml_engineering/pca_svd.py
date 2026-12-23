"""Principal Component Analysis (PCA) via SVD with explained variance ratios."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "ML-009",
    "title": "PCA via SVD Dimensionality Reduction",
    "category": "ml_engineering",
    "problem_statement": (
        "Project correlated high-dimensional numeric data onto orthogonal principal axes "
        "capturing maximum variance while enabling approximate inverse reconstruction."
    ),
    "explanation": (
        "Centers X using training column means and computes economy SVD (X_c = U S V^T). "
        "Principal directions are top rows of V^T and explained variance equals "
        "S^2 / (n - 1), avoiding explicit covariance matrix squaring for numerical stability."
    ),
    "time_complexity": "O(min(n*d^2, n^2*d)) economy SVD",
    "space_complexity": "O(n*k + k*d) for k retained components",
    "applications": [
        "Dimensionality reduction before clustering or visualization",
        "Noise filtering via low-rank reconstruction",
        "Diagnosing collinearity via variance concentration",
    ],
    "limitations": [
        "Captures linear orthogonal variance directions only.",
        "Sensitive to feature scale; standardize features with unequal units first.",
    ],
    "example_input": "180 correlated 5D samples lying near a 2D subspace",
    "example_output": "Top 2 components explain > 95% total variance",
}


class PCASVD:
    def __init__(self, n_components: int = 2) -> None:
        self.n_components = n_components
        self.mean_: np.ndarray | None = None
        self.components_: np.ndarray | None = None
        self.explained_variance_ratio_: np.ndarray | None = None

    def fit(self, X: np.ndarray) -> PCASVD:
        arr = np.asarray(X, dtype=float)
        self.mean_ = arr.mean(axis=0)
        centered = arr - self.mean_
        _, singular, vt = np.linalg.svd(centered, full_matrices=False)
        denom = max(len(arr) - 1, 1)
        variances = (singular**2) / denom
        total_var = float(np.sum(variances))
        ratios = variances / total_var if total_var > 0 else np.zeros_like(variances)
        self.components_ = vt[: self.n_components]
        self.explained_variance_ratio_ = ratios[: self.n_components]
        return self

    def transform(self, X: np.ndarray) -> np.ndarray:
        assert self.mean_ is not None and self.components_ is not None
        return np.asarray((np.asarray(X, dtype=float) - self.mean_) @ self.components_.T, dtype=float)

    def inverse_transform(self, Z: np.ndarray) -> np.ndarray:
        assert self.mean_ is not None and self.components_ is not None
        return np.asarray(np.asarray(Z, dtype=float) @ self.components_ + self.mean_, dtype=float)


def run_experiment() -> dict:
    rng = np.random.default_rng(9)
    latent = rng.normal(size=(180, 2))
    proj = np.array([[2.0, -1.0, 0.5, 1.5, -0.8], [-0.5, 1.8, 1.2, -0.6, 1.4]])
    X = latent @ proj + rng.normal(scale=0.1, size=(180, 5))

    pca = PCASVD(n_components=2).fit(X)
    Z = pca.transform(X)
    X_hat = pca.inverse_transform(Z)
    recon_mse = float(np.mean((X - X_hat) ** 2))
    assert pca.explained_variance_ratio_ is not None
    orth_err = float(np.max(np.abs(pca.components_ @ pca.components_.T - np.eye(2))))
    return build_result(
        task_id="ML-009",
        title=str(EXPERIMENT_META["title"]),
        parameters={"samples": 180, "features": 5, "n_components": 2},
        metrics={
            "explained_variance_ratio": [round(float(v), 4) for v in pca.explained_variance_ratio_],
            "cumulative_variance": round(float(np.sum(pca.explained_variance_ratio_)), 4),
            "reconstruction_mse": round(recon_mse, 5),
            "orthogonality_error": round(orth_err, 12),
        },
        observations=[
            "Top 2 singular axes captured nearly all variance of the noisy 2D-embedded 5D dataset.",
            "Principal axes remained orthonormal to machine precision.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
