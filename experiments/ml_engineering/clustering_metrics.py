"""Internal cluster validation metrics: Silhouette and Davies-Bouldin scores."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "ML-030",
    "title": "Silhouette & Davies-Bouldin Metrics",
    "category": "ml_engineering",
    "problem_statement": (
        "Score unsupervised clustering quality without ground-truth labels by balancing "
        "intra-cluster cohesion against inter-cluster separation."
    ),
    "explanation": (
        "Silhouette computes (b - a) / max(a, b) in [-1, 1] per point (higher is better) "
        "from pairwise Euclidean distances. Davies-Bouldin averages max_j (S_i + S_j) / d(c_i, c_j) "
        "(lower is better) using centroid scatter ratios."
    ),
    "time_complexity": "Silhouette O(n^2 * d); Davies-Bouldin O(n * d + k^2 * d)",
    "space_complexity": "O(n^2) pairwise distance matrix",
    "applications": [
        "Selecting optimal cluster count k without ground-truth labels",
        "Automated unsupervised clustering regression checks",
        "Comparing K-Means, DBSCAN, and agglomerative partitions",
    ],
    "limitations": [
        "Both metrics favor compact convex clusters over elongated or ring manifolds.",
        "Exact Silhouette distance matrix becomes expensive for very large n.",
    ],
    "example_input": "90 points in 3 well-separated clusters vs randomized label assignment",
    "example_output": "High Silhouette & low DB for true clusters; opposite for random labels",
}


def silhouette_score_np(X: np.ndarray, labels: np.ndarray) -> float:
    arr = np.asarray(X, dtype=float)
    labs = np.asarray(labels)
    unique = np.unique(labs)
    if len(unique) < 2:
        return 0.0
    dists = np.linalg.norm(arr[:, None, :] - arr[None, :, :], axis=2)
    scores = np.zeros(len(arr), dtype=float)
    for i in range(len(arr)):
        same = labs == labs[i]
        same_count = int(np.sum(same))
        a = 0.0 if same_count <= 1 else float(np.sum(dists[i, same]) / (same_count - 1))
        b = np.inf
        for other in unique:
            if other == labs[i]:
                continue
            other_mask = labs == other
            b = min(b, float(np.mean(dists[i, other_mask])))
        denom = max(a, b)
        scores[i] = 0.0 if denom == 0.0 else (b - a) / denom
    return float(np.mean(scores))


def davies_bouldin_score_np(X: np.ndarray, labels: np.ndarray) -> float:
    arr = np.asarray(X, dtype=float)
    labs = np.asarray(labels)
    unique = np.unique(labs)
    k = len(unique)
    if k < 2:
        return 0.0
    centroids = np.vstack([arr[labs == c].mean(axis=0) for c in unique])
    scatters = np.array(
        [float(np.mean(np.linalg.norm(arr[labs == c] - centroids[idx], axis=1))) for idx, c in enumerate(unique)],
        dtype=float,
    )
    c_dists = np.linalg.norm(centroids[:, None, :] - centroids[None, :, :], axis=2)
    ratios = np.zeros(k, dtype=float)
    for i in range(k):
        worst = 0.0
        for j in range(k):
            if i != j and c_dists[i, j] > 0.0:
                worst = max(worst, float((scatters[i] + scatters[j]) / c_dists[i, j]))
        ratios[i] = worst
    return float(np.mean(ratios))


def run_experiment() -> dict:
    rng = np.random.default_rng(30)
    c0 = rng.normal([-4.0, 0.0], 0.5, size=(30, 2))
    c1 = rng.normal([0.0, 4.0], 0.5, size=(30, 2))
    c2 = rng.normal([4.0, 0.0], 0.5, size=(30, 2))
    X = np.vstack([c0, c1, c2])
    y_good = np.array([0] * 30 + [1] * 30 + [2] * 30)
    y_bad = rng.integers(0, 3, size=90)

    sil_good = silhouette_score_np(X, y_good)
    sil_bad = silhouette_score_np(X, y_bad)
    db_good = davies_bouldin_score_np(X, y_good)
    db_bad = davies_bouldin_score_np(X, y_bad)
    return build_result(
        task_id="ML-030",
        title=str(EXPERIMENT_META["title"]),
        parameters={"samples": 90, "clusters": 3},
        metrics={
            "good_silhouette": round(sil_good, 4),
            "random_silhouette": round(sil_bad, 4),
            "good_davies_bouldin": round(db_good, 4),
            "random_davies_bouldin": round(db_bad, 4),
        },
        observations=[
            f"True partition scored Silhouette={sil_good:.4f} vs random {sil_bad:.4f}.",
            f"Davies-Bouldin confirmed sharper separation ({db_good:.4f} vs {db_bad:.4f}).",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
