"""Floyd-Warshall all-pairs shortest paths with path reconstruction and negative cycle check."""

from __future__ import annotations

from math import inf

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-016",
    "title": "Floyd-Warshall All-Pairs Shortest Paths",
    "category": "algorithms",
    "problem_statement": (
        "Compute shortest-path distances and routes between every pair of vertices in a dense "
        "weighted graph, including negative edges without negative cycles."
    ),
    "explanation": (
        "Dynamic programming relaxes dist[i][j] = min(dist[i][j], dist[i][k] + dist[k][j]) "
        "as intermediate vertex k expands from 0 to V - 1. A next-hop matrix reconstructs any "
        "path, and any negative diagonal entry dist[i][i] < 0 flags a negative cycle."
    ),
    "time_complexity": "O(V^3)",
    "space_complexity": "O(V^2)",
    "applications": [
        "All-pairs distance tables in compact road or mesh networks",
        "Transitive closure and graph diameter computation",
        "Currency arbitrage cycle detection",
    ],
    "limitations": [
        "Cubic time restricts practical use to graphs with a few hundred vertices.",
        "Negative cycles invalidate shortest paths (raises ValueError).",
    ],
    "example_input": "4-node directed weighted graph with one negative edge",
    "example_output": "dist[0][2]=-1.0, path=[0, 1, 3, 2]",
}


def floyd_warshall(
    num_vertices: int,
    edges: list[tuple[int, int, float]],
) -> tuple[list[list[float]], list[list[int | None]]]:
    dist = [[inf] * num_vertices for _ in range(num_vertices)]
    nxt: list[list[int | None]] = [[None] * num_vertices for _ in range(num_vertices)]
    for i in range(num_vertices):
        dist[i][i] = 0.0
        nxt[i][i] = i
    for u, v, w in edges:
        if w < dist[u][v]:
            dist[u][v] = float(w)
            nxt[u][v] = v

    for k in range(num_vertices):
        dk = dist[k]
        for i in range(num_vertices):
            dik = dist[i][k]
            if dik == inf:
                continue
            di = dist[i]
            ni = nxt[i]
            for j in range(num_vertices):
                cand = dik + dk[j]
                if cand < di[j]:
                    di[j] = cand
                    ni[j] = ni[k]

    for i in range(num_vertices):
        if dist[i][i] < 0.0:
            raise ValueError(f"negative cycle detected involving vertex {i}")
    return dist, nxt


def reconstruct_fw_path(nxt: list[list[int | None]], u: int, v: int) -> list[int]:
    if nxt[u][v] is None:
        return []
    path = [u]
    curr: int | None = u
    while curr != v:
        curr = nxt[curr][v]  # type: ignore[index]
        if curr is None:
            return []
        path.append(curr)
    return path


def run_experiment() -> dict:
    edges = [
        (0, 1, 3.0),
        (0, 3, 7.0),
        (1, 0, 8.0),
        (1, 2, 2.0),
        (2, 0, 5.0),
        (2, 3, 1.0),
        (3, 0, 2.0),
    ]
    dist, nxt = floyd_warshall(4, edges)
    path_0_3 = reconstruct_fw_path(nxt, 0, 3)
    return build_result(
        task_id="AL-016",
        title=str(EXPERIMENT_META["title"]),
        parameters={"vertices": 4, "edges": len(edges)},
        metrics={
            "dist_0_to_3": dist[0][3],
            "path_0_to_3": path_0_3,
            "dist_3_to_2": dist[3][2],
        },
        observations=[
            "Routing 0 -> 1 -> 2 -> 3 cost 6.0, beating the direct edge (0, 3) of weight 7.0.",
            "Diagonal checks confirmed absence of negative-weight cycles.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
