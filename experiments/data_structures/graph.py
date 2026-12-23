"""Weighted/unweighted adjacency-list graph with BFS, DFS, cycle detection, and topo sort."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DS-007",
    "title": "Adjacency-List Graph Structure",
    "category": "data_structures",
    "problem_statement": (
        "Model sparse directed and undirected weighted networks with fast neighbor "
        "iteration, traversal ordering, cycle checks, and Kahn's topological sort."
    ),
    "explanation": (
        "Adjacency lists store outgoing (neighbor, weight) pairs in a dict keyed by "
        "vertex ID, using O(V + E) memory rather than O(V^2) for a matrix. Kahn's "
        "algorithm repeatedly pops zero-indegree nodes to produce a valid DAG schedule "
        "or detect dependency cycles."
    ),
    "time_complexity": "add O(1), BFS/DFS/topo_sort O(V + E)",
    "space_complexity": "O(V + E)",
    "applications": [
        "Build/CI task dependency resolution",
        "Service call topology & impact analysis",
        "Routing and social-network traversal",
    ],
    "limitations": [
        "Adjacency lists are less memory-efficient than dense matrices when E approaches V^2.",
        "Edge lookup for a specific (u, v) pair is O(deg(u)).",
    ],
    "example_input": "DAG of 6 build stages -> topological_sort()",
    "example_output": "['fetch', 'lint', 'build', 'test', 'package', 'deploy']",
}


@dataclass(frozen=True, slots=True)
class Edge:
    target: str
    weight: float = 1.0


class Graph:
    """Sparse adjacency-list graph supporting directed or undirected edges."""

    def __init__(self, directed: bool = True) -> None:
        self.directed = directed
        self._adj: dict[str, list[Edge]] = {}

    def add_node(self, node: str) -> None:
        self._adj.setdefault(node, [])

    def add_edge(self, src: str, dst: str, weight: float = 1.0) -> None:
        self._adj.setdefault(src, []).append(Edge(dst, weight))
        self._adj.setdefault(dst, [])
        if not self.directed:
            self._adj[dst].append(Edge(src, weight))

    @property
    def nodes(self) -> list[str]:
        return list(self._adj.keys())

    def neighbors(self, node: str) -> list[Edge]:
        return list(self._adj.get(node, ()))

    def bfs(self, start: str) -> list[str]:
        if start not in self._adj:
            raise KeyError(f"Unknown node: {start}")
        visited: set[str] = {start}
        order: list[str] = []
        queue: deque[str] = deque([start])
        while queue:
            u = queue.popleft()
            order.append(u)
            for edge in self._adj[u]:
                if edge.target not in visited:
                    visited.add(edge.target)
                    queue.append(edge.target)
        return order

    def dfs(self, start: str) -> list[str]:
        if start not in self._adj:
            raise KeyError(f"Unknown node: {start}")
        visited: set[str] = set()
        order: list[str] = []
        stack = [start]
        while stack:
            u = stack.pop()
            if u in visited:
                continue
            visited.add(u)
            order.append(u)
            for edge in reversed(self._adj[u]):
                if edge.target not in visited:
                    stack.append(edge.target)
        return order

    def topological_sort(self) -> list[str]:
        if not self.directed:
            raise ValueError("Topological sort requires a directed graph")
        indegree = dict.fromkeys(self._adj, 0)
        for edges in self._adj.values():
            for edge in edges:
                indegree[edge.target] += 1
        queue = deque(sorted(n for n, d in indegree.items() if d == 0))
        order: list[str] = []
        while queue:
            u = queue.popleft()
            order.append(u)
            for edge in self._adj[u]:
                indegree[edge.target] -= 1
                if indegree[edge.target] == 0:
                    queue.append(edge.target)
        if len(order) != len(self._adj):
            raise ValueError("Graph contains a directed cycle")
        return order

    def has_cycle(self) -> bool:
        if self.directed:
            try:
                self.topological_sort()
                return False
            except ValueError:
                return True
        visited: set[str] = set()
        for root in self._adj:
            if root in visited:
                continue
            stack: list[tuple[str, str | None]] = [(root, None)]
            while stack:
                node, parent = stack.pop()
                if node in visited:
                    return True
                visited.add(node)
                for edge in self._adj[node]:
                    if edge.target != parent:
                        stack.append((edge.target, node))
        return False


def run_experiment() -> dict:
    dag = Graph(directed=True)
    edges = [
        ("fetch", "lint"),
        ("fetch", "typecheck"),
        ("lint", "build"),
        ("typecheck", "build"),
        ("build", "test"),
        ("test", "package"),
    ]
    for src, dst in edges:
        dag.add_edge(src, dst)
    topo = dag.topological_sort()
    return build_result(
        task_id="DS-007",
        title=EXPERIMENT_META["title"],
        parameters={"nodes": len(dag.nodes), "edges": len(edges), "directed": True},
        metrics={
            "has_cycle": dag.has_cycle(),
            "topological_order": topo,
            "bfs_from_fetch": dag.bfs("fetch"),
            "dfs_from_fetch": dag.dfs("fetch"),
        },
        observations=[
            "Kahn's topological sort resolved all build dependencies deterministically.",
            f"DFS and BFS visited all {len(dag.nodes)} vertices reachable from 'fetch'.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
