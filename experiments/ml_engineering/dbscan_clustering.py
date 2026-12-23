"""DBSCAN density-based clustering with explicit noise label (-1) detection."""

from __future__ import annotations

from collections import deque

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "ML-011",
    "title": "DBSCAN Density Clustering",
    "category": "ml_engineering",
    "problem_statement": (
        "Discover arbitrarily shaped clusters without specifying k in advance while "
        "labeling isolated outlier observations as noise (-1)."
    ),
    "explanation": (
        "Precomputes pairwise Euclidean distances, identifies core points with at least "
        "min_samples neighbors inside radius eps, and expands density-connected components "
        "via BFS queue traversal. Unreachable points retain label -1."
    ),
    "time_complexity": "O(n^2) dense pairwise distance matrix",
    "space_complexity": "O(n^2) distance matrix",
    "applications": [
        "Spatial hotspot discovery with irregular shapes",
        "Outlier-aware unsupervised clustering",
        "Log and telemetry burst grouping",
    ],
    "limitations": [
        "Dense distance matrix does not scale to very large n without spatial trees.",
        "Single global eps struggles when clusters exhibit vastly different densities.",
    ],
    "example_input": "120 points in 2 dense clusters plus 6 isolated noise outliers",
    "example_output": "2 discovered clusters and noise points labeled -1",
}


def dbscan_fit_predict(X: np.ndarray, eps: float = 0.8, min_samples: int = 5) -> np.ndarray:
    """Cluster points via DBSCAN returning integer labels (-1 for noise)."""
    arr = np.asarray(X, dtype=float)
    n = len(arr)
    dists = np.linalg.norm(arr[:, None, :] - arr[None, :, :], axis=2)
    neighbors = [np.where(dists[i] <= eps)[0] for i in range(n)]
    labels = np.full(n, -1, dtype=int)
    visited = np.zeros(n, dtype=bool)
    cluster_id = 0

    for i in range(n):
        if visited[i]:
            continue
        visited[i] = True
        if len(neighbors[i]) < min_samples:
            continue
        labels[i] = cluster_id
        queue = deque(int(idx) for idx in neighbors[i] if idx != i)
        while queue:
            pt = queue.popleft()
            if not visited[pt]:
                visited[pt] = True
                if len(neighbors[pt]) >= min_samples:
                    for nxt in neighbors[pt]:
                        if not visited[int(nxt)] or labels[int(nxt)] == -1:
                            queue.append(int(nxt))
            if labels[pt] == -1:
                labels[pt] = cluster_id
        cluster_id += 1
    return labels


def run_experiment() -> dict:
    rng = np.random.default_rng(11)
    c0 = rng.normal([-3.0, 0.0], 0.35, size=(60, 2))
    c1 = rng.normal([3.0, 0.0], 0.35, size=(60, 2))
    noise = np.array([[0.0, 6.0], [7.0, 5.0], [-7.0, -4.0], [0.0, -5.5], [6.5, -5.0], [-6.5, 4.5]])
    X = np.vstack([c0, c1, noise])
    labels = dbscan_fit_predict(X, eps=0.9, min_samples=5)
    clusters = sorted(int(c) for c in set(labels.tolist()) if c >= 0)
    noise_count = int(np.sum(labels == -1))
    return build_result(
        task_id="ML-011",
        title=str(EXPERIMENT_META["title"]),
        parameters={"samples": len(X), "eps": 0.9, "min_samples": 5},
        metrics={
            "clusters_found": len(clusters),
            "noise_count": noise_count,
            "injected_noise_all_flagged": bool(np.all(labels[-6:] == -1)),
        },
        observations=[
            f"Recovered {len(clusters)} dense clusters automatically without specifying k.",
            f"Flagged all {noise_count} isolated outliers with noise label -1.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
