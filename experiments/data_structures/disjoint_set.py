"""Disjoint Set Union (Union-Find) with union by size and iterative path compression."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DS-012",
    "title": "Disjoint Set Union (Union-Find)",
    "category": "data_structures",
    "problem_statement": (
        "Track dynamic equivalence classes across n elements to merge sets and query "
        "connectivity in near-constant amortized time."
    ),
    "explanation": (
        "Elements begin as singleton rooted trees. union attaches the smaller tree under the "
        "larger tree's root (union by size), while find flattens traversed links directly to "
        "the root (path compression), giving amortized O(alpha(n)) inverse-Ackermann cost."
    ),
    "time_complexity": "find/union/connected O(alpha(n)) amortized",
    "space_complexity": "O(n) for parent and size arrays",
    "applications": [
        "Kruskal minimum spanning tree cycle checks",
        "Connected components and image region labeling",
        "Incremental network reachability tracking",
    ],
    "limitations": [
        "Standard Union-Find does not support splitting sets once merged.",
        "Fixed integer universe [0, n) unless paired with an external key map.",
    ],
    "example_input": "n=8; union (0,1),(1,2),(3,4),(5,6),(6,7),(2,4)",
    "example_output": "components=2, connected(0,4)=True, connected(0,5)=False",
}


class DisjointSet:
    """Union-Find structure with union by size and path compression."""

    def __init__(self, n: int) -> None:
        if n < 0:
            raise ValueError("n must be non-negative")
        self._parent = list(range(n))
        self._size = [1] * n
        self._components = n

    def find(self, x: int) -> int:
        if not 0 <= x < len(self._parent):
            raise IndexError(f"element {x} out of range [0, {len(self._parent)})")
        root = x
        while self._parent[root] != root:
            root = self._parent[root]
        while self._parent[x] != root:
            nxt = self._parent[x]
            self._parent[x] = root
            x = nxt
        return root

    def union(self, a: int, b: int) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self._size[ra] < self._size[rb]:
            ra, rb = rb, ra
        self._parent[rb] = ra
        self._size[ra] += self._size[rb]
        self._components -= 1
        return True

    def connected(self, a: int, b: int) -> bool:
        return self.find(a) == self.find(b)

    def component_size(self, x: int) -> int:
        return self._size[self.find(x)]

    @property
    def components(self) -> int:
        return self._components


def run_experiment() -> dict:
    dsu = DisjointSet(8)
    edges = [(0, 1), (1, 2), (3, 4), (5, 6), (6, 7), (2, 4), (0, 3)]
    redundant = sum(1 for u, v in edges if not dsu.union(u, v))
    return build_result(
        task_id="DS-012",
        title=str(EXPERIMENT_META["title"]),
        parameters={"elements": 8, "unions_attempted": len(edges)},
        metrics={
            "components": dsu.components,
            "redundant_edges": redundant,
            "largest_component": max(dsu.component_size(i) for i in range(8)),
            "connected_0_4": dsu.connected(0, 4),
            "connected_0_5": dsu.connected(0, 5),
        },
        observations=[
            "Iterative path compression avoided recursion depth limits on deep chains.",
            "Edge (0, 3) was detected as redundant without altering component count.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
