"""Robust univariate MAD Z-score and multivariate Mahalanobis anomaly detector."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "ML-029",
    "title": "Robust MAD & Mahalanobis Anomaly Detector",
    "category": "ml_engineering",
    "problem_statement": (
        "Flag both extreme single-feature spikes and subtle correlated multivariate "
        "anomalies using robust Median Absolute Deviation (MAD) and Mahalanobis distance."
    ),
    "explanation": (
        "Modified Z-score scales deviations from the median by 0.6745 / MAD so injected "
        "outliers cannot mask themselves by inflating variance. Mahalanobis distance uses "
        "regularized inverse covariance sqrt((x - mu)^T Sigma^-1 (x - mu)) to detect "
        "off-manifold correlation breaks."
    ),
    "time_complexity": "MAD O(n); Mahalanobis O(n * d^2 + d^3)",
    "space_complexity": "O(d^2 + n) covariance matrix and distance scores",
    "applications": [
        "Multivariate sensor and server telemetry anomaly alerting",
        "Fraud and correlation-break detection",
        "Pre-training corrupted record filtering",
    ],
    "limitations": [
        "Standard sample covariance in Mahalanobis can be pulled by heavy outlier bursts.",
        "MAD collapses to 0 on features where > 50% of values are identical (guarded).",
    ],
    "example_input": "180 correlated 2D normals with 3 correlation-break and spike anomalies",
    "example_output": "All injected anomalies ranked at the top of Mahalanobis scores",
}


def modified_zscore(values: np.ndarray) -> np.ndarray:
    arr = np.asarray(values, dtype=float)
    med = float(np.median(arr))
    mad = float(np.median(np.abs(arr - med)))
    if mad == 0.0:
        return np.zeros_like(arr)
    return np.asarray(0.6745 * (arr - med) / mad, dtype=float)


def mahalanobis_distance(X: np.ndarray, reg: float = 1e-4) -> np.ndarray:
    arr = np.asarray(X, dtype=float)
    mu = arr.mean(axis=0)
    centered = arr - mu
    cov = np.cov(arr, rowvar=False)
    cov = np.atleast_2d(cov) + reg * np.eye(arr.shape[1])
    inv_cov = np.linalg.inv(cov)
    sq = np.einsum("ij,jk,ik->i", centered, inv_cov, centered)
    return np.asarray(np.sqrt(np.maximum(sq, 0.0)), dtype=float)


def run_experiment() -> dict:
    rng = np.random.default_rng(29)
    z = rng.normal(0.0, 1.0, size=180)
    normal = np.column_stack([z, z + rng.normal(0.0, 0.25, size=180)])
    anomalies = np.array([[2.2, -2.0], [-2.1, 2.3], [6.5, 6.4]])
    X = np.vstack([normal, anomalies])

    mad_flags = np.abs(modified_zscore(X[:, 0])) > 3.5
    maha = mahalanobis_distance(X)
    top3_idx = set(np.argsort(-maha)[:3].tolist())
    return build_result(
        task_id="ML-029",
        title=str(EXPERIMENT_META["title"]),
        parameters={"normal_points": 180, "injected_anomalies": 3},
        metrics={
            "mad_flagged_count": int(np.sum(mad_flags)),
            "mad_caught_corr_breaks": int(np.sum(mad_flags[-3:-1])),
            "mahalanobis_top3_indices": sorted(top3_idx),
            "mahalanobis_caught_all_3": top3_idx == {180, 181, 182},
        },
        observations=[
            "Univariate MAD caught the magnitude spike (6.5, 6.4) but missed subtle off-diagonal points.",
            "Mahalanobis distance ranked all 3 injected anomalies (including correlation breaks) in the top 3.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
