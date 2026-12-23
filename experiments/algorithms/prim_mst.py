"""Prim's Minimum Spanning Tree algorithm using a binary min-heap."""

from __future__ import annotations

import heapq

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-017",
    "title": "Prim Minimum Spanning Tree",
    "category": "algorithms",
    "problem_statement": (
        "Connect all vertices of an undirected weighted graph with minimum total edge weight "
        "and no cycles."
    ),
    "explanation": (
        "Starting from an arbitrary seed vertex, Prim's algorithm repeatedly pops the cheapest "
        "edge crossing the cut between visited and unvisited vertices via a min-heap, adding "
        "the new vertex and pushing its outgoing frontier edges."
    ),
    "time_complexity": "O((V + E) log V) with binary heap",
    "space_complexity": "O(V + E)",
    "applications": [
        "Fiber-optic, utility, and backbone network design",
        "Minimum-cost clustering initialization",
        "Approximation backbone for metric TSP",
    ],
    "limitations": [
        "Disconnected graphs produce a spanning tree only for the start component (raises ValueError here).",
        "Requires undirected graphs with symmetric edge weights.",
    ],
    "example_input": "5 vertices connected with 7 weighted edges",
    "example_output": "mst_cost=16.0, edge_count=4",
}


def prim_mst(
    nodes: list[str],
    edges: list[tuple[str, str, float]],
    start: str | None = None,
) -> tuple[float, list[tuple[str, str, float]]]:
    if not nodes:
        return 0.0, []
    adj: dict[str, list[tuple[str, float]]] = {u: [] for u in nodes}
    for u, v, w in edges:
        adj[u].append((v, float(w)))
        adj[v].append((u, float(w)))

    seed = nodes[0] if start is None else start
    visited = {seed}
    heap: list[tuple[float, str, str]] = [(w, seed, nbr) for nbr, w in adj[seed]]
    heapq.heapify(heap)
    mst_edges: list[tuple[str, str, float]] = []
    total_cost = 0.0

    while heap and len(visited) < len(nodes):
        w, u, v = heapq.heappop(heap)
        if v in visited:
            continue
        visited.add(v)
        mst_edges.append((u, v, w))
        total_cost += w
        for nxt, nw in adj[v]:
            if nxt not in visited:
                heapq.heappush(heap, (nw, v, nxt))

    if len(visited) != len(nodes):
        raise ValueError("graph is disconnected; MST does not span all vertices")
    return total_cost, mst_edges


def run_experiment() -> dict:
    nodes = ["A", "B", "C", "D", "E"]
    edges = [
        ("A", "B", 2.0),
        ("A", "C", 3.0),
        ("B", "C", 1.0),
        ("B", "D", 4.0),
        ("C", "D", 5.0),
        ("C", "E", 6.0),
        ("D", "E", 7.0),
    ]
    cost, mst = prim_mst(nodes, edges, start="A")
    return build_result(
        task_id="AL-017",
        title=str(EXPERIMENT_META["title"]),
        parameters={"vertices": len(nodes), "edges": len(edges)},
        metrics={
            "total_cost": cost,
            "edge_count": len(mst),
            "edges": [[u, v, w] for u, v, w in mst],
        },
        observations=[
            "Greedy cut selection assembled V - 1 = 4 acyclic edges of minimum total cost 13.0.",
            "Skipping already-visited targets handled lazy duplicate heap entries cleanly.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
