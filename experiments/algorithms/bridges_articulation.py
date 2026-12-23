"""Tarjan low-link algorithm for undirected graph bridges and articulation points."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-019",
    "title": "Graph Bridges & Articulation Points",
    "category": "algorithms",
    "problem_statement": (
        "Identify single-point-of-failure edges (bridges) and vertices (articulation points) "
        "whose removal disconnects an undirected network."
    ),
    "explanation": (
        "DFS tracks discovery time tin[u] and earliest reachable ancestor low[u]. Tree edge "
        "(u, v) is a bridge iff low[v] > tin[u]. Vertex u is an articulation point if it is a "
        "DFS root with >= 2 children or a non-root with some child satisfying low[v] >= tin[u]."
    ),
    "time_complexity": "O(V + E)",
    "space_complexity": "O(V + E)",
    "applications": [
        "Network reliability and single-point-of-failure auditing",
        "Biconnected component decomposition",
        "Supply-chain bottleneck identification",
    ],
    "limitations": [
        "Assumes simple undirected graphs without parallel edges (parallel edges cancel bridges).",
        "Recursive DFS may need iterative conversion on deep path graphs.",
    ],
    "example_input": "7-node network with two triangles joined by edge (2,3) and tail (5,6)",
    "example_output": "bridges=[(2,3),(5,6)], articulation_points=[2,3,5]",
}


def find_bridges_and_articulation(
    num_vertices: int,
    edges: list[tuple[int, int]],
) -> tuple[list[tuple[int, int]], list[int]]:
    adj: list[list[int]] = [[] for _ in range(num_vertices)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)

    tin = [-1] * num_vertices
    low = [0] * num_vertices
    timer = 0
    bridges: list[tuple[int, int]] = []
    art_points: set[int] = set()

    def dfs(u: int, parent: int) -> None:
        nonlocal timer
        tin[u] = low[u] = timer
        timer += 1
        children = 0
        for v in adj[u]:
            if v == parent:
                continue
            if tin[v] != -1:
                low[u] = min(low[u], tin[v])
            else:
                children += 1
                dfs(v, u)
                low[u] = min(low[u], low[v])
                if low[v] > tin[u]:
                    bridges.append((min(u, v), max(u, v)))
                if parent != -1 and low[v] >= tin[u]:
                    art_points.add(u)
        if parent == -1 and children >= 2:
            art_points.add(u)

    for i in range(num_vertices):
        if tin[i] == -1:
            dfs(i, -1)

    return sorted(bridges), sorted(art_points)


def run_experiment() -> dict:
    edges = [(0, 1), (1, 2), (2, 0), (2, 3), (3, 4), (4, 5), (5, 3), (5, 6)]
    bridges, arts = find_bridges_and_articulation(7, edges)
    return build_result(
        task_id="AL-019",
        title=str(EXPERIMENT_META["title"]),
        parameters={"vertices": 7, "edges": len(edges)},
        metrics={
            "bridges": [list(b) for b in bridges],
            "articulation_points": arts,
        },
        observations=[
            "Strict inequality low[v] > tin[u] isolated both critical link edges (2,3) and (5,6).",
            "Weak inequality low[v] >= tin[u] captured vertices 2, 3, and 5 as cut vertices.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
