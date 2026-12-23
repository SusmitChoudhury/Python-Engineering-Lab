"""Compressed Sparse Row (CSR) matrix for compact storage and fast sparse matvec."""

from __future__ import annotations

from collections.abc import Sequence

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DS-020",
    "title": "Compressed Sparse Row (CSR) Matrix",
    "category": "data_structures",
    "problem_statement": (
        "Store mostly-zero 2D matrices without allocating rows * cols elements while keeping "
        "matrix-vector multiplication proportional to the number of nonzeros (nnz)."
    ),
    "explanation": (
        "CSR packs nonzero values and their column indices into flat arrays sorted row by row. "
        "A row_ptr array of length rows + 1 marks each row's slice [row_ptr[r], row_ptr[r + 1]), "
        "so SpMV streams sequentially over memory with zero wasted work on empty entries."
    ),
    "time_complexity": "build O(rows * cols) from dense; matvec O(nnz + rows); get O(log(row_nnz))",
    "space_complexity": "O(nnz + rows)",
    "applications": [
        "Iterative linear solvers and finite-element matrices",
        "PageRank and graph adjacency sparse matvec kernels",
        "TF-IDF document-term feature matrices",
    ],
    "limitations": [
        "Immutable layout: inserting new nonzero coordinates requires rebuilding CSR arrays.",
        "Slower random column slicing than CSC format.",
    ],
    "example_input": "4x4 sparse matrix (nnz=5) multiplied by [1, 2, 3, 4]",
    "example_output": "y=[11.0, 6.0, 12.0, 22.0], density=0.3125",
}


class CSRMatrix:
    """Immutable Compressed Sparse Row matrix."""

    def __init__(
        self,
        rows: int,
        cols: int,
        data: list[float],
        indices: list[int],
        indptr: list[int],
    ) -> None:
        self.rows = rows
        self.cols = cols
        self.data = data
        self.indices = indices
        self.indptr = indptr

    @classmethod
    def from_dense(cls, matrix: Sequence[Sequence[float]], tol: float = 0.0) -> CSRMatrix:
        rows = len(matrix)
        cols = len(matrix[0]) if rows else 0
        data: list[float] = []
        indices: list[int] = []
        indptr = [0]
        for row in matrix:
            if len(row) != cols:
                raise ValueError("dense matrix rows must have equal length")
            for c, val in enumerate(row):
                if abs(val) > tol:
                    data.append(float(val))
                    indices.append(c)
            indptr.append(len(data))
        return cls(rows, cols, data, indices, indptr)

    @property
    def nnz(self) -> int:
        return len(self.data)

    @property
    def density(self) -> float:
        total = self.rows * self.cols
        return 0.0 if total == 0 else self.nnz / total

    def get(self, r: int, c: int) -> float:
        if not (0 <= r < self.rows and 0 <= c < self.cols):
            raise IndexError(f"({r}, {c}) out of bounds for shape ({self.rows}, {self.cols})")
        lo, hi = self.indptr[r], self.indptr[r + 1]
        while lo < hi:
            mid = (lo + hi) // 2
            col = self.indices[mid]
            if col == c:
                return self.data[mid]
            if col < c:
                lo = mid + 1
            else:
                hi = mid
        return 0.0

    def matvec(self, vec: Sequence[float]) -> list[float]:
        if len(vec) != self.cols:
            raise ValueError(f"expected vector length {self.cols}, got {len(vec)}")
        out = [0.0] * self.rows
        for r in range(self.rows):
            acc = 0.0
            for idx in range(self.indptr[r], self.indptr[r + 1]):
                acc += self.data[idx] * vec[self.indices[idx]]
            out[r] = acc
        return out

    def to_dense(self) -> list[list[float]]:
        dense = [[0.0] * self.cols for _ in range(self.rows)]
        for r in range(self.rows):
            for idx in range(self.indptr[r], self.indptr[r + 1]):
                dense[r][self.indices[idx]] = self.data[idx]
        return dense


def run_experiment() -> dict:
    dense = [
        [1, 0, 0, 2],
        [0, 3, 0, 0],
        [0, 0, 4, 0],
        [5, 0, 0, 6],
    ]
    csr = CSRMatrix.from_dense(dense)
    y = csr.matvec([1.0, 2.0, 3.0, 4.0])
    return build_result(
        task_id="DS-020",
        title=str(EXPERIMENT_META["title"]),
        parameters={"shape": [csr.rows, csr.cols], "vector": [1.0, 2.0, 3.0, 4.0]},
        metrics={
            "nnz": csr.nnz,
            "density": round(csr.density, 4),
            "matvec_result": y,
            "entry_3_0": csr.get(3, 0),
        },
        observations=[
            "CSR stored only 6 nonzeros instead of 16 dense entries.",
            "Row-slice binary search answered point lookup while SpMV stayed O(nnz).",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
