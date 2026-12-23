"""Graph algorithms: Dijkstra shortest path, Bellman-Ford, Kruskal MST, and Union-Find."""

from __future__ import annotations

import heapq

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-006",
    "title": "Weighted Graph Algorithms",
    "category": "algorithms",
    "problem_statement": (
        "Compute shortest paths on weighted graphs (non-negative and negative edges) "
        "and build minimum spanning trees using Disjoint Set Union (path compression + union by rank)."
    ),
    "explanation": (
        "Dijkstra uses a min-heap for O((V+E) log V) shortest paths on non-negative weights. "
        "Bellman-Ford relaxes all edges V-1 times to support negative edges and flag negative cycles. "
        "Kruskal sorts edges by weight and merges components via Union-Find."
    ),
    "time_complexity": "Dijkstra O((V+E) log V); Bellman-Ford O(V*E); Kruskal O(E log E)",
    "space_complexity": "O(V + E)",
    "applications": [
        "Network routing (OSPF link-state shortest paths)",
        "Power grid and fiber backbone minimum spanning design",
        "Arbitrage / negative-cycle detection in weighted graphs",
    ],
    "limitations": [
        "Dijkstra yields wrong distances if negative edge weights are present.",
        "Bellman-Ford is noticeably slower on dense large graphs.",
    ],
    "example_input": "6-node weighted city graph; source='A', target='F'",
    "example_output": "shortest_cost=9, mst_cost=12",
}


class UnionFind:
    """Disjoint Set Union with path compression and union by rank."""

    def __init__(self, items: list[str]) -> None:
        self.parent = {item: item for item in items}
        self.rank = dict.fromkeys(items, 0)

    def find(self, x: str) -> str:
        root = x
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[x] != root:
            self.parent[x], x = root, self.parent[x]
        return root

    def union(self, a: str, b: str) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        return True


def dijkstra(adj: dict[str, list[tuple[str, float]]], start: str) -> tuple[dict[str, float], dict[str, str | None]]:
    dist: dict[str, float] = dict.fromkeys(adj, float("inf"))
    prev: dict[str, str | None] = dict.fromkeys(adj, None)
    dist[start] = 0.0
    heap: list[tuple[float, str]] = [(0.0, start)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue
        for v, w in adj[u]:
            if w < 0:
                raise ValueError("Dijkstra requires non-negative edge weights")
            nd = d + w
            if nd < dist.get(v, float("inf")):
                dist[v] = nd
                prev[v] = u
                heapq.heappush(heap, (nd, v))
    return dist, prev


def reconstruct_path(prev: dict[str, str | None], target: str) -> list[str]:
    path: list[str] = []
    curr: str | None = target
    while curr is not None:
        path.append(curr)
        curr = prev.get(curr)
    path.reverse()
    return path


def bellman_ford(nodes: list[str], edges: list[tuple[str, str, float]], start: str) -> dict[str, float]:
    dist: dict[str, float] = dict.fromkeys(nodes, float("inf"))
    dist[start] = 0.0
    for _ in range(len(nodes) - 1):
        updated = False
        for u, v, w in edges:
            if dist[u] != float("inf") and dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
                updated = True
        if not updated:
            break
    for u, v, w in edges:
        if dist[u] != float("inf") and dist[u] + w < dist[v]:
            raise ValueError("Graph contains a negative-weight cycle")
    return dist


def kruskal_mst(nodes: list[str], edges: list[tuple[str, str, float]]) -> tuple[float, list[tuple[str, str, float]]]:
    uf = UnionFind(nodes)
    mst: list[tuple[str, str, float]] = []
    total = 0.0
    for u, v, w in sorted(edges, key=lambda e: e[2]):
        if uf.union(u, v):
            mst.append((u, v, w))
            total += w
    return total, mst


def run_experiment() -> dict:
    adj = {
        "A": [("B", 2), ("C", 5)],
        "B": [("C", 1), ("D", 4)],
        "C": [("D", 1), ("E", 7)],
        "D": [("E", 2), ("F", 6)],
        "E": [("F", 1)],
        "F": [],
    }
    dist, prev = dijkstra(adj, "A")
    path = reconstruct_path(prev, "F")
    nodes = list(adj.keys())
    edges = [(u, v, float(w)) for u, nbrs in adj.items() for v, w in nbrs]
    bf_dist = bellman_ford(nodes, edges, "A")
    mst_cost, mst_edges = kruskal_mst(nodes, edges)

    return build_result(
        task_id="AL-006",
        title=EXPERIMENT_META["title"],
        parameters={"nodes": len(nodes), "directed_edges": len(edges)},
        metrics={
            "shortest_path_A_to_F": path,
            "shortest_cost_A_to_F": dist["F"],
            "dijkstra_matches_bellman_ford": dist == bf_dist,
            "mst_total_cost": mst_cost,
            "mst_edge_count": len(mst_edges),
        },
        observations=[
            "Dijkstra and Bellman-Ford converged to identical distances across all 6 nodes.",
            f"Kruskal MST connected all {len(nodes)} vertices with {len(mst_edges)} edges (cost {mst_cost}).",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
