"""Bisect-backed sorted collection with O(log N) lookup and percentile queries."""

from __future__ import annotations

import bisect
import math

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-028",
    "title": "Bisect Sorted Collection and Percentiles",
    "category": "python_internals",
    "problem_statement": (
        "Maintain a sorted sequence incrementally for fast membership checks, range "
        "queries, and repeated exact percentile lookups without re-sorting on each query."
    ),
    "explanation": (
        "bisect_left and bisect_right locate insertion and range boundaries in O(log N) "
        "comparisons. Because the backing list remains sorted, percentile queries become "
        "O(1) index lookups instead of O(N log N) sorts."
    ),
    "time_complexity": "lookup/percentile O(log N)/O(1); insort O(N) list shift",
    "space_complexity": "O(N) contiguous Python list",
    "applications": [
        "Latency sliding-window histograms for small-to-medium streams",
        "Interval and threshold bucket classification",
        "Maintained leaderboards and range-filtered score tables",
    ],
    "limitations": [
        "list.insert shifts trailing elements in O(N); very large streams prefer balanced trees or B-trees.",
        "Values must be mutually comparable.",
    ],
    "example_input": "samples=[45, 12, 88, 23, 64, 19, 31], range_query(20, 65)",
    "example_output": "range=[23, 31, 45, 64], p50=31, p95=88",
}


class SortedSamples:
    """Sorted numeric list supporting bisect-powered queries and percentiles."""

    def __init__(self, initial: list[float] | None = None) -> None:
        self._items: list[float] = sorted(initial) if initial else []

    def add(self, value: float) -> None:
        bisect.insort(self._items, value)

    def __contains__(self, value: float) -> bool:
        idx = bisect.bisect_left(self._items, value)
        return idx < len(self._items) and self._items[idx] == value

    def __len__(self) -> int:
        return len(self._items)

    def range_query(self, low: float, high: float) -> list[float]:
        """Return all values satisfying low <= x <= high."""
        left = bisect.bisect_left(self._items, low)
        right = bisect.bisect_right(self._items, high)
        return self._items[left:right]

    def percentile(self, pct: float) -> float:
        """Compute nearest-rank percentile in O(1) from the sorted array."""
        if not self._items:
            raise ValueError("cannot compute percentile of empty collection")
        if not (0.0 <= pct <= 100.0):
            raise ValueError("percentile must be within [0, 100]")
        idx = min(len(self._items) - 1, max(0, math.ceil((pct / 100.0) * len(self._items)) - 1))
        return self._items[idx]

    def to_list(self) -> list[float]:
        return list(self._items)


def run_experiment() -> dict:
    samples = SortedSamples([45, 12, 88, 23, 64, 19, 31])
    samples.add(52)
    window = samples.range_query(20, 65)
    return build_result(
        task_id="PI-028",
        title=str(EXPERIMENT_META["title"]),
        parameters={"count": len(samples), "range": [20, 65]},
        metrics={
            "sorted_values": samples.to_list(),
            "range_values": window,
            "contains_52": 52 in samples,
            "contains_99": 99 in samples,
            "p50": samples.percentile(50),
            "p95": samples.percentile(95),
        },
        observations=[
            "bisect_left and bisect_right extracted inclusive range slices in O(log N + K).",
            "Percentiles resolved directly by nearest-rank indexing without re-sorting.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
