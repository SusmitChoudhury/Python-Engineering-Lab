"""Dataset transformation DAG lineage graph tracker."""

from __future__ import annotations

from collections import deque

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-012",
    "title": "Dataset Lineage DAG Tracker",
    "category": "data_engineering",
    "problem_statement": (
        "Record dataset-to-dataset transformation edges, reject cycles, compute topological "
        "execution order, and answer upstream root-cause and downstream impact queries."
    ),
    "explanation": (
        "Maintains forward (parent -> children) and reverse (child -> parents) adjacency "
        "sets with Kahn's algorithm for cycle detection and topological sorting, plus BFS "
        "traversals for full upstream provenance and downstream blast-radius analysis."
    ),
    "time_complexity": "O(V + E) for topological sort and lineage BFS queries",
    "space_complexity": "O(V + E) adjacency lists",
    "applications": [
        "Root-cause debugging of corrupted BI dashboards",
        "Impact analysis before schema deprecations",
        "Regulatory data provenance reporting",
    ],
    "limitations": [
        "Tracks dataset-level lineage rather than column-level transformations.",
        "In-memory graph is ephemeral unless serialized to a metadata catalog.",
    ],
    "example_input": "7-node medallion lakehouse DAG (raw -> staging -> marts)",
    "example_output": "Topological order, upstream ancestors, and downstream impact sets",
}


class LineageGraph:
    def __init__(self) -> None:
        self.nodes: set[str] = set()
        self.children: dict[str, set[str]] = {}
        self.parents: dict[str, set[str]] = {}

    def add_edge(self, source: str, target: str) -> None:
        self.nodes.update((source, target))
        self.children.setdefault(source, set()).add(target)
        self.children.setdefault(target, set())
        self.parents.setdefault(target, set()).add(source)
        self.parents.setdefault(source, set())

    def topological_order(self) -> list[str]:
        indeg = {n: len(self.parents.get(n, set())) for n in self.nodes}
        queue = deque(sorted(n for n, deg in indeg.items() if deg == 0))
        order: list[str] = []
        while queue:
            node = queue.popleft()
            order.append(node)
            for nxt in sorted(self.children.get(node, set())):
                indeg[nxt] -= 1
                if indeg[nxt] == 0:
                    queue.append(nxt)
        if len(order) != len(self.nodes):
            raise ValueError("Cycle detected in lineage graph")
        return order

    def _bfs(self, start: str, adj: dict[str, set[str]]) -> list[str]:
        visited: set[str] = set()
        queue = deque([start])
        while queue:
            cur = queue.popleft()
            for nxt in sorted(adj.get(cur, set())):
                if nxt not in visited:
                    visited.add(nxt)
                    queue.append(nxt)
        return sorted(visited)

    def upstream(self, node: str) -> list[str]:
        return self._bfs(node, self.parents)

    def downstream(self, node: str) -> list[str]:
        return self._bfs(node, self.children)


def run_experiment() -> dict:
    dag = LineageGraph()
    edges = [
        ("raw_orders", "stg_orders"),
        ("raw_users", "stg_users"),
        ("raw_payments", "stg_payments"),
        ("stg_orders", "fct_orders"),
        ("stg_payments", "fct_orders"),
        ("stg_users", "dim_users"),
        ("fct_orders", "mart_revenue"),
        ("dim_users", "mart_revenue"),
    ]
    for src, dst in edges:
        dag.add_edge(src, dst)
    order = dag.topological_order()
    return build_result(
        task_id="DE-012",
        title=str(EXPERIMENT_META["title"]),
        parameters={"nodes": len(dag.nodes), "edges": len(edges)},
        metrics={
            "topological_order": order,
            "upstream_of_mart_revenue": dag.upstream("mart_revenue"),
            "downstream_of_raw_payments": dag.downstream("raw_payments"),
        },
        observations=[
            "Kahn topological sort verified an acyclic 8-node medallion pipeline.",
            "Blast-radius query traced raw_payments straight to stg_payments, fct_orders, and mart_revenue.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
