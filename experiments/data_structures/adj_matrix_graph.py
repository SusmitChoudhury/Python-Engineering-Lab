"""Dense Adjacency Matrix Graph supporting O(1) edge checks and matrix path powers."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DS-019",
    "title": "Adjacency Matrix Graph",
    "category": "data_structures",
    "problem_statement": (
        "Represent a dense directed or undirected weighted graph with O(1) edge existence checks, "
        "constant-time weight updates, and algebraic degree/reachability queries."
    ),
    "explanation": (
        "An n x n matrix stores edge weights directly at row u, column v (None denotes absence). "
        "Matrix multiplication of the boolean adjacency matrix counts walks of exact length k, "
        "while degree and neighbor queries scan row u in O(n)."
    ),
    "time_complexity": "has_edge/add_edge/remove_edge O(1); neighbors/degree O(n); space O(V^2)",
    "space_complexity": "O(V^2)",
    "applications": [
        "Dense transport or correlation networks",
        "Floyd-Warshall all-pairs shortest path input",
        "Small-graph walk counting and algebraic connectivity",
    ],
    "limitations": [
        "Quadratic memory wastes space on sparse graphs with E << V^2.",
        "Vertex count is fixed at construction time.",
    ],
    "example_input": "V=4 directed; edges (0,1,2),(1,2,3),(2,3,1),(0,3,9)",
    "example_output": "has_edge(1,2)=True, walks_len_2(0,2)=1, out_degree(0)=2",
}


class AdjMatrixGraph:
    """Fixed-size weighted graph backed by a dense V x V matrix."""

    def __init__(self, num_vertices: int, directed: bool = False) -> None:
        if num_vertices < 0:
            raise ValueError("num_vertices must be non-negative")
        self.num_vertices = num_vertices
        self.directed = directed
        self._mat: list[list[float | None]] = [[None] * num_vertices for _ in range(num_vertices)]

    def _check(self, u: int) -> None:
        if not 0 <= u < self.num_vertices:
            raise IndexError(f"vertex {u} out of range [0, {self.num_vertices})")

    def add_edge(self, u: int, v: int, weight: float = 1.0) -> None:
        self._check(u)
        self._check(v)
        self._mat[u][v] = float(weight)
        if not self.directed:
            self._mat[v][u] = float(weight)

    def remove_edge(self, u: int, v: int) -> None:
        self._check(u)
        self._check(v)
        self._mat[u][v] = None
        if not self.directed:
            self._mat[v][u] = None

    def has_edge(self, u: int, v: int) -> bool:
        self._check(u)
        self._check(v)
        return self._mat[u][v] is not None

    def weight(self, u: int, v: int) -> float | None:
        self._check(u)
        self._check(v)
        return self._mat[u][v]

    def neighbors(self, u: int) -> list[tuple[int, float]]:
        self._check(u)
        return [(v, w) for v, w in enumerate(self._mat[u]) if w is not None]

    def degree(self, u: int) -> int:
        return len(self.neighbors(u))

    def walks_of_length_2(self) -> list[list[int]]:
        """Return A^2 where entry (u, v) counts 2-edge walks from u to v."""
        n = self.num_vertices
        a = [[1 if cell is not None else 0 for cell in row] for row in self._mat]
        out = [[0] * n for _ in range(n)]
        for i in range(n):
            for k in range(n):
                if a[i][k]:
                    for j in range(n):
                        out[i][j] += a[k][j]
        return out

    def edge_count(self) -> int:
        total = sum(1 for row in self._mat for cell in row if cell is not None)
        if self.directed:
            return total
        diag = sum(1 for i in range(self.num_vertices) if self._mat[i][i] is not None)
        return (total - diag) // 2 + diag


def run_experiment() -> dict:
    g = AdjMatrixGraph(4, directed=True)
    for u, v, w in ((0, 1, 2), (1, 2, 3), (2, 3, 1), (0, 2, 5), (0, 3, 9)):
        g.add_edge(u, v, w)
    w2 = g.walks_of_length_2()
    return build_result(
        task_id="DS-019",
        title=str(EXPERIMENT_META["title"]),
        parameters={"vertices": g.num_vertices, "directed": g.directed},
        metrics={
            "edge_count": g.edge_count(),
            "out_degree_0": g.degree(0),
            "walks_len_2_0_to_3": w2[0][3],
            "has_edge_1_2": g.has_edge(1, 2),
        },
        observations=[
            "Direct indexing answered edge existence and weight queries in O(1).",
            "Squaring the binary adjacency matrix yielded exact 2-hop walk counts between all pairs.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
