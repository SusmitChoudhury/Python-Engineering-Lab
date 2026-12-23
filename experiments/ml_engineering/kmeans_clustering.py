"""K-Means clustering with k-means++ initialization in pure NumPy."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "ML-010",
    "title": "K-Means Clustering (k-means++)",
    "category": "ml_engineering",
    "problem_statement": (
        "Partition unlabeled numeric vectors into k compact clusters minimizing "
        "within-cluster sum of squared Euclidean distances (inertia)."
    ),
    "explanation": (
        "Seeds initial centroids via k-means++ probability weighting proportional to "
        "squared distance from the nearest chosen center, then alternates vectorized "
        "nearest-centroid assignment and mean update until convergence."
    ),
    "time_complexity": "O(iters * n * k * d)",
    "space_complexity": "O(n * k + k * d)",
    "applications": [
        "Customer segmentation and behavioral cohorts",
        "Vector quantization and prototype discovery",
        "Exploratory clustering of standardized embeddings",
    ],
    "limitations": [
        "Assumes convex spherical clusters of comparable size and variance.",
        "Requires choosing k ahead of time and can stall in local optima.",
    ],
    "example_input": "180 synthetic 2D points around 3 separated Gaussian centers",
    "example_output": "3 recovered centroids with monotonic inertia reduction",
}


class KMeansPP:
    def __init__(self, k: int = 3, max_iter: int = 100, seed: int = 0) -> None:
        self.k = k
        self.max_iter = max_iter
        self.seed = seed
        self.centroids_: np.ndarray | None = None
        self.labels_: np.ndarray | None = None
        self.inertia_: float = 0.0
        self.n_iter_: int = 0

    def _init_centroids(self, X: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        n = len(X)
        first = int(rng.integers(0, n))
        centers = [X[first]]
        for _ in range(1, self.k):
            dists_sq = np.min(
                np.sum((X[:, None, :] - np.vstack(centers)[None, :, :]) ** 2, axis=2),
                axis=1,
            )
            total = float(np.sum(dists_sq))
            if total == 0.0:
                idx = int(rng.integers(0, n))
            else:
                probs = dists_sq / total
                idx = int(rng.choice(n, p=probs))
            centers.append(X[idx])
        return np.vstack(centers)

    def fit(self, X: np.ndarray) -> KMeansPP:
        arr = np.asarray(X, dtype=float)
        rng = np.random.default_rng(self.seed)
        centroids = self._init_centroids(arr, rng)
        labels = np.zeros(len(arr), dtype=int)
        for it in range(1, self.max_iter + 1):
            dists_sq = np.sum((arr[:, None, :] - centroids[None, :, :]) ** 2, axis=2)
            labels = np.argmin(dists_sq, axis=1)
            new_centroids = centroids.copy()
            for c in range(self.k):
                members = arr[labels == c]
                if len(members) > 0:
                    new_centroids[c] = members.mean(axis=0)
            self.n_iter_ = it
            if np.allclose(new_centroids, centroids, atol=1e-6):
                centroids = new_centroids
                break
            centroids = new_centroids
        final_dists = np.sum((arr[:, None, :] - centroids[None, :, :]) ** 2, axis=2)
        self.centroids_ = centroids
        self.labels_ = labels
        self.inertia_ = float(np.sum(final_dists[np.arange(len(arr)), labels]))
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        assert self.centroids_ is not None
        arr = np.asarray(X, dtype=float)
        dists_sq = np.sum((arr[:, None, :] - self.centroids_[None, :, :]) ** 2, axis=2)
        return np.asarray(np.argmin(dists_sq, axis=1), dtype=int)


def run_experiment() -> dict:
    rng = np.random.default_rng(10)
    c0 = rng.normal([-4.0, -3.0], 0.6, size=(60, 2))
    c1 = rng.normal([4.0, -2.0], 0.6, size=(60, 2))
    c2 = rng.normal([0.0, 4.5], 0.6, size=(60, 2))
    X = np.vstack([c0, c1, c2])
    km = KMeansPP(k=3, seed=10).fit(X)
    assert km.labels_ is not None
    counts = sorted(int(np.sum(km.labels_ == i)) for i in range(3))
    return build_result(
        task_id="ML-010",
        title=str(EXPERIMENT_META["title"]),
        parameters={"samples": len(X), "k": 3, "seed": 10},
        metrics={
            "inertia": round(km.inertia_, 3),
            "n_iter": km.n_iter_,
            "cluster_sizes": counts,
        },
        observations=[
            f"k-means++ converged in {km.n_iter_} iterations with balanced cluster sizes {counts}.",
            "Spread-out centroid seeding avoided collapsed clusters on the 3-mode synthetic data.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
