"""Tarjan's single-pass DFS algorithm for Strongly Connected Components (SCCs)."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-018",
    "title": "Tarjan Strongly Connected Components",
    "category": "algorithms",
    "problem_statement": (
        "Partition a directed graph into maximal mutually reachable vertex sets (SCCs) in a "
        "single linear DFS pass."
    ),
    "explanation": (
        "DFS assigns each vertex a discovery index and tracks lowlink (smallest discovery index "
        "reachable while remaining on the active stack). Whenever lowlink[u] == index[u], u is "
        "the root of an SCC and popping the stack down to u emits that component."
    ),
    "time_complexity": "O(V + E)",
    "space_complexity": "O(V) auxiliary arrays and stack",
    "applications": [
        "Detecting circular dependencies in package/module graphs",
        "2-SAT boolean satisfiability solvers",
        "Condensing directed graphs into a component DAG",
    ],
    "limitations": [
        "Recursive DFS hits Python's recursion limit on very deep linear chains (>1000 nodes).",
        "Emits SCCs in reverse topological order of the condensation DAG.",
    ],
    "example_input": "8-node directed graph with 3 mutually reachable cycles",
    "example_output": "3 SCCs: [['a','b','e'], ['c','d','h'], ['f','g']]",
}


def tarjan_scc(nodes: list[str], edges: list[tuple[str, str]]) -> list[list[str]]:
    adj: dict[str, list[str]] = {u: [] for u in nodes}
    for u, v in edges:
        adj[u].append(v)

    index_counter = 0
    index: dict[str, int] = {}
    lowlink: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    components: list[list[str]] = []

    def strongconnect(u: str) -> None:
        nonlocal index_counter
        index[u] = index_counter
        lowlink[u] = index_counter
        index_counter += 1
        stack.append(u)
        on_stack.add(u)

        for v in adj[u]:
            if v not in index:
                strongconnect(v)
                lowlink[u] = min(lowlink[u], lowlink[v])
            elif v in on_stack:
                lowlink[u] = min(lowlink[u], index[v])

        if lowlink[u] == index[u]:
            comp: list[str] = []
            while True:
                w = stack.pop()
                on_stack.remove(w)
                comp.append(w)
                if w == u:
                    break
            components.append(sorted(comp))

    for node in nodes:
        if node not in index:
            strongconnect(node)

    return components


def run_experiment() -> dict:
    nodes = ["a", "b", "c", "d", "e", "f", "g", "h"]
    edges = [
        ("a", "b"),
        ("b", "c"),
        ("b", "e"),
        ("b", "f"),
        ("c", "d"),
        ("c", "g"),
        ("d", "c"),
        ("d", "h"),
        ("e", "a"),
        ("e", "f"),
        ("f", "g"),
        ("g", "f"),
        ("h", "d"),
        ("h", "g"),
    ]
    sccs = tarjan_scc(nodes, edges)
    return build_result(
        task_id="AL-018",
        title=str(EXPERIMENT_META["title"]),
        parameters={"vertices": len(nodes), "edges": len(edges)},
        metrics={"scc_count": len(sccs), "components": sccs},
        observations=[
            "Single-pass DFS avoided building the transpose graph required by Kosaraju.",
            "on_stack membership guarded cross-edges from corrupting lowlink values.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
