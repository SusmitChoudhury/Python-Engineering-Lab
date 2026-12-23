"""Fenwick Tree (Binary Indexed Tree) for prefix sums and point updates."""

from __future__ import annotations

from collections.abc import Sequence

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DS-011",
    "title": "Fenwick Tree (Binary Indexed Tree)",
    "category": "data_structures",
    "problem_statement": (
        "Maintain dynamic cumulative frequencies with minimal memory while supporting O(log n) "
        "point increments, prefix sums, and range sum queries."
    ),
    "explanation": (
        "Using 1-based indexing, entry i stores the sum of a power-of-two block determined by "
        "its lowest set bit (i & -i). Updates add that bit to walk covering ancestors, while "
        "prefix queries subtract it to sum disjoint blocks in at most log2(n) steps."
    ),
    "time_complexity": "build O(n), add/prefix_sum/range_sum O(log n)",
    "space_complexity": "O(n) with a single flat array of length n + 1",
    "applications": [
        "Dynamic frequency tables and inversion counting",
        "Arithmetic coding cumulative probability updates",
        "Lightweight prefix-sum maintenance over counters",
    ],
    "limitations": [
        "Only handles invertible group operations such as addition/subtraction, not min/max.",
        "Range updates require a second BIT or difference-array encoding.",
    ],
    "example_input": "values=[3, 2, -1, 6, 5, 4, -3, 3]; range_sum(2, 6)",
    "example_output": "14.0",
}


class FenwickTree:
    """1-indexed Binary Indexed Tree built in O(n) time."""

    def __init__(self, values: Sequence[float]) -> None:
        self._n = len(values)
        self._bit = [0.0] * (self._n + 1)
        for i, val in enumerate(values, start=1):
            self._bit[i] += float(val)
            parent = i + (i & -i)
            if parent <= self._n:
                self._bit[parent] += self._bit[i]

    def add(self, index: int, delta: float) -> None:
        """Add delta to 0-based index."""
        if not 0 <= index < self._n:
            raise IndexError(f"index {index} out of range [0, {self._n})")
        i = index + 1
        while i <= self._n:
            self._bit[i] += float(delta)
            i += i & -i

    def prefix_sum(self, count: int) -> float:
        """Return sum of first count elements: values[0:count]."""
        if not 0 <= count <= self._n:
            raise IndexError(f"count {count} out of range [0, {self._n}]")
        total = 0.0
        i = count
        while i > 0:
            total += self._bit[i]
            i -= i & -i
        return total

    def range_sum(self, left: int, right: int) -> float:
        """Return sum over half-open interval [left, right)."""
        if not 0 <= left <= right <= self._n:
            raise IndexError(f"invalid range [{left}, {right}) for length {self._n}")
        return self.prefix_sum(right) - self.prefix_sum(left)

    def __len__(self) -> int:
        return self._n


def run_experiment() -> dict:
    values = [3, 2, -1, 6, 5, 4, -3, 3]
    ft = FenwickTree(values)
    initial_range = ft.range_sum(2, 6)
    ft.add(3, 4)
    updated_range = ft.range_sum(2, 6)
    return build_result(
        task_id="DS-011",
        title=str(EXPERIMENT_META["title"]),
        parameters={"array_length": len(values), "delta_index": 3, "delta": 4},
        metrics={
            "initial_range_sum_2_6": initial_range,
            "updated_range_sum_2_6": updated_range,
            "total_sum": ft.prefix_sum(len(values)),
        },
        observations=[
            "Linear-time parent propagation initialized the BIT in one pass.",
            "Adding +4 at index 3 updated prefix queries in O(log n) with half the space of a segment tree.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
