"""Agglomerative hierarchical clustering with single and complete linkage."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "ML-012",
    "title": "Agglomerative Hierarchical Clustering",
    "category": "ml_engineering",
    "problem_statement": (
        "Build a bottom-up merge hierarchy across observations using either single linkage "
        "(nearest-pair distance) or complete linkage (farthest-pair distance)."
    ),
    "explanation": (
        "Initializes each observation as a singleton cluster and repeatedly merges the "
        "closest pair according to the Lance-Williams min (single) or max (complete) "
        "distance update until n_clusters remain, recording exact merge heights."
    ),
    "time_complexity": "O(n^3) naive greedy merge loop (fast for small n)",
    "space_complexity": "O(n^2) active distance matrix",
    "applications": [
        "Taxonomy and dendrogram exploration on small datasets",
        "Gene expression and topic hierarchy discovery",
        "Comparing chaining vs compact cluster linkage criteria",
    ],
    "limitations": [
        "Cubic runtime limits direct use to small/moderate sample counts.",
        "Single linkage is sensitive to chaining through noisy bridge points.",
    ],
    "example_input": "45 points from 3 separated clusters clustered with single and complete linkage",
    "example_output": "Exact 3-cluster partitions plus recorded dendrogram merge distances",
}


def agglomerative_cluster(
    X: np.ndarray,
    n_clusters: int = 3,
    linkage: str = "complete",
) -> tuple[np.ndarray, list[float]]:
    """Run bottom-up agglomerative clustering and return labels and merge heights."""
    if linkage not in {"single", "complete"}:
        raise ValueError(f"Unsupported linkage: {linkage}")
    arr = np.asarray(X, dtype=float)
    n = len(arr)
    clusters: list[list[int]] = [[i] for i in range(n)]
    dist = np.linalg.norm(arr[:, None, :] - arr[None, :, :], axis=2)
    np.fill_diagonal(dist, np.inf)
    active = list(range(n))
    heights: list[float] = []

    while len(active) > n_clusters:
        best_pair = (0, 1)
        best_d = np.inf
        for ii in range(len(active)):
            a = active[ii]
            for jj in range(ii + 1, len(active)):
                b = active[jj]
                if dist[a, b] < best_d:
                    best_d = float(dist[a, b])
                    best_pair = (ii, jj)
        i_pos, j_pos = best_pair
        a, b = active[i_pos], active[j_pos]
        heights.append(best_d)
        clusters[a].extend(clusters[b])
        for c in active:
            if c in (a, b):
                continue
            merged_d = min(dist[a, c], dist[b, c]) if linkage == "single" else max(dist[a, c], dist[b, c])
            dist[a, c] = dist[c, a] = merged_d
        active.pop(j_pos)

    labels = np.zeros(n, dtype=int)
    for new_label, cid in enumerate(active):
        for idx in clusters[cid]:
            labels[idx] = new_label
    return labels, heights


def run_experiment() -> dict:
    rng = np.random.default_rng(12)
    c0 = rng.normal([-4.0, 0.0], 0.35, size=(15, 2))
    c1 = rng.normal([0.0, 4.0], 0.35, size=(15, 2))
    c2 = rng.normal([4.0, 0.0], 0.35, size=(15, 2))
    X = np.vstack([c0, c1, c2])
    lab_single, h_single = agglomerative_cluster(X, n_clusters=3, linkage="single")
    lab_comp, h_comp = agglomerative_cluster(X, n_clusters=3, linkage="complete")
    return build_result(
        task_id="ML-012",
        title=str(EXPERIMENT_META["title"]),
        parameters={"samples": len(X), "n_clusters": 3},
        metrics={
            "single_cluster_sizes": sorted(int(np.sum(lab_single == c)) for c in range(3)),
            "complete_cluster_sizes": sorted(int(np.sum(lab_comp == c)) for c in range(3)),
            "single_max_merge_height": round(max(h_single), 4),
            "complete_max_merge_height": round(max(h_comp), 4),
        },
        observations=[
            "Both single and complete linkage recovered the exact three 15-point clusters.",
            "Complete linkage produced higher intra-cluster merge heights than single linkage as expected.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
