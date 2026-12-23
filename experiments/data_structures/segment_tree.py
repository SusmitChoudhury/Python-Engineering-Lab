"""Iterative Segment Tree for O(log n) point updates and range sum/min queries."""

from __future__ import annotations

from collections.abc import Sequence
from math import inf

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DS-010",
    "title": "Range Sum/Min Segment Tree",
    "category": "data_structures",
    "problem_statement": (
        "Answer repeated range sum and range minimum queries over a mutable array without "
        "paying O(n) per query or O(n) per prefix rebuild."
    ),
    "explanation": (
        "An iterative bottom-up binary tree stored in a flat array of length 2n keeps input "
        "elements in leaves [n, 2n) and associative aggregates in internal nodes [1, n). Point "
        "updates climb to the root and inclusive-exclusive queries fold boundary pairs in O(log n)."
    ),
    "time_complexity": "build O(n), point update O(log n), range query O(log n)",
    "space_complexity": "O(n) contiguous flat array (2n entries)",
    "applications": [
        "Real-time telemetry interval min/max/sum dashboards",
        "Event-time window aggregation with late updates",
        "Order-book depth range queries",
    ],
    "limitations": [
        "Requires an associative binary operation (and identity element).",
        "Point-update form does not include lazy propagation for bulk range assignments.",
    ],
    "example_input": "values=[5, 2, 6, 3, 1, 7, 4, 8]; sum(1, 5); min(1, 5)",
    "example_output": "sum=12, min=1",
}


class SegmentTree:
    """Iterative segment tree maintaining both range sum and range minimum."""

    def __init__(self, values: Sequence[float]) -> None:
        self._n = len(values)
        self._sum = [0.0] * (2 * self._n)
        self._min = [inf] * (2 * self._n)
        for i, val in enumerate(values):
            self._sum[self._n + i] = float(val)
            self._min[self._n + i] = float(val)
        for i in range(self._n - 1, 0, -1):
            left, right = i << 1, (i << 1) | 1
            self._sum[i] = self._sum[left] + self._sum[right]
            self._min[i] = min(self._min[left], self._min[right])

    def update(self, index: int, value: float) -> None:
        if not 0 <= index < self._n:
            raise IndexError(f"index {index} out of range [0, {self._n})")
        pos = self._n + index
        self._sum[pos] = float(value)
        self._min[pos] = float(value)
        pos >>= 1
        while pos:
            left, right = pos << 1, (pos << 1) | 1
            self._sum[pos] = self._sum[left] + self._sum[right]
            self._min[pos] = min(self._min[left], self._min[right])
            pos >>= 1

    def query_sum(self, left: int, right: int) -> float:
        """Return sum over half-open interval [left, right)."""
        self._validate_range(left, right)
        res = 0.0
        lo, hi = left + self._n, right + self._n
        while lo < hi:
            if lo & 1:
                res += self._sum[lo]
                lo += 1
            if hi & 1:
                hi -= 1
                res += self._sum[hi]
            lo >>= 1
            hi >>= 1
        return res

    def query_min(self, left: int, right: int) -> float:
        """Return minimum over half-open interval [left, right)."""
        self._validate_range(left, right)
        if left == right:
            raise ValueError("cannot compute minimum of empty range")
        res = inf
        lo, hi = left + self._n, right + self._n
        while lo < hi:
            if lo & 1:
                res = min(res, self._min[lo])
                lo += 1
            if hi & 1:
                hi -= 1
                res = min(res, self._min[hi])
            lo >>= 1
            hi >>= 1
        return res

    def _validate_range(self, left: int, right: int) -> None:
        if not (0 <= left <= right <= self._n):
            raise IndexError(f"invalid range [{left}, {right}) for length {self._n}")

    def __len__(self) -> int:
        return self._n


def run_experiment() -> dict:
    values = [5, 2, 6, 3, 1, 7, 4, 8]
    st = SegmentTree(values)
    s1 = st.query_sum(1, 5)
    m1 = st.query_min(1, 5)
    st.update(4, 10)
    s2 = st.query_sum(1, 5)
    m2 = st.query_min(1, 5)
    return build_result(
        task_id="DS-010",
        title=str(EXPERIMENT_META["title"]),
        parameters={"array_length": len(values), "query_range": "[1, 5)"},
        metrics={
            "initial_sum": s1,
            "initial_min": m1,
            "updated_sum": s2,
            "updated_min": m2,
        },
        observations=[
            "Iterative 2n layout avoided recursion overhead for both sum and min aggregates.",
            "Updating index 4 from 1 to 10 shifted sum by +9 and raised min from 1 to 2.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
