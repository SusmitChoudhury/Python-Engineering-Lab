"""Longest / critical path computation in weighted Directed Acyclic Graphs (DAGs)."""

from __future__ import annotations

from collections import deque
from math import inf

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-014",
    "title": "DAG Longest / Critical Path",
    "category": "algorithms",
    "problem_statement": (
        "Find the maximum-weight path and critical dependency chain in a weighted DAG for "
        "scheduling, build pipelines, and project makespan analysis."
    ),
    "explanation": (
        "Kahn's algorithm produces a topological order and detects cycles. Relaxing edges in "
        "topological order maximizes dist[v] = max(dist[v], dist[u] + w) in a single linear "
        "pass, even with negative edge weights."
    ),
    "time_complexity": "O(V + E)",
    "space_complexity": "O(V + E)",
    "applications": [
        "Critical Path Method (CPM) project scheduling",
        "CI/CD build graph makespan estimation",
        "Static timing analysis in digital circuits",
    ],
    "limitations": [
        "Raises ValueError if the directed graph contains a cycle.",
        "Finds one critical path when multiple paths tie for maximum weight.",
    ],
    "example_input": "nodes=A..E; weighted edges modeling task durations",
    "example_output": "critical_length=14.0, path=['A','B','D','E']",
}


def dag_longest_path(
    nodes: list[str],
    edges: list[tuple[str, str, float]],
    source: str | None = None,
) -> tuple[float, list[str]]:
    """Return (max_weight, critical_path) from source, or over all sources if None."""
    adj: dict[str, list[tuple[str, float]]] = {u: [] for u in nodes}
    indeg: dict[str, int] = dict.fromkeys(nodes, 0)
    for u, v, w in edges:
        adj[u].append((v, float(w)))
        indeg[v] += 1

    queue = deque(u for u in nodes if indeg[u] == 0)
    topo: list[str] = []
    while queue:
        u = queue.popleft()
        topo.append(u)
        for v, _ in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                queue.append(v)

    if len(topo) != len(nodes):
        raise ValueError("graph contains a cycle; longest path is undefined")

    dist = {u: (0.0 if source is None else -inf) for u in nodes}
    if source is not None:
        dist[source] = 0.0
    prev: dict[str, str | None] = dict.fromkeys(nodes)

    for u in topo:
        if dist[u] == -inf:
            continue
        for v, w in adj[u]:
            cand = dist[u] + w
            if cand > dist[v]:
                dist[v] = cand
                prev[v] = u

    end = max(nodes, key=lambda u: dist[u])
    if dist[end] == -inf:
        return -inf, []
    path: list[str] = []
    curr: str | None = end
    while curr is not None:
        path.append(curr)
        curr = prev[curr]
    path.reverse()
    return dist[end], path


def run_experiment() -> dict:
    nodes = ["A", "B", "C", "D", "E", "F"]
    edges = [
        ("A", "B", 3.0),
        ("A", "C", 2.0),
        ("B", "D", 6.0),
        ("C", "D", 1.0),
        ("C", "E", 4.0),
        ("D", "F", 5.0),
        ("E", "F", 2.0),
    ]
    length, path = dag_longest_path(nodes, edges, source="A")
    return build_result(
        task_id="AL-014",
        title=str(EXPERIMENT_META["title"]),
        parameters={"nodes": len(nodes), "edges": len(edges), "source": "A"},
        metrics={"critical_length": length, "critical_path": path},
        observations=[
            "Topological relaxation resolved the global optimum in O(V + E) without NP-hard search.",
            "Path A -> B -> D -> F dominates C-branch tasks for total makespan 14.0.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
