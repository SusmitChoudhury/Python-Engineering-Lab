"""Linear, binary, jump, and exponential search implementations."""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-001",
    "title": "Searching Algorithms Comparison",
    "category": "algorithms",
    "problem_statement": (
        "Locate target keys in ordered and unordered sequences while comparing asymptotic "
        "lookup counts across linear, binary, jump, and exponential search strategies."
    ),
    "explanation": (
        "Linear search scans sequentially without precondition. Binary search halves the "
        "interval each step on sorted data. Jump search steps in blocks of sqrt(n) for "
        "cache-friendly forward scanning. Exponential search doubles bounds from index 1 "
        "before binary searching, excelling when matches appear near the front or in unbounded streams."
    ),
    "time_complexity": "linear O(n), jump O(sqrt(n)), binary O(log n), exponential O(log i)",
    "space_complexity": "O(1) iterative for all implementations",
    "applications": [
        "Time-series index lookup and bisect range slicing",
        "Versioned release regression bisection",
        "Bounded search in streaming monotonic logs",
    ],
    "limitations": [
        "Binary, jump, and exponential searches strictly require sorted input.",
        "Exponential search provides little benefit over binary search for near-end keys.",
    ],
    "example_input": "sorted range(0, 200_000, 2), target=184_320",
    "example_output": "index=92160 across all 4 strategies",
}


def linear_search(items: Sequence[Any], target: Any) -> int:
    for idx, val in enumerate(items):
        if val == target:
            return idx
    return -1


def binary_search(items: Sequence[Any], target: Any) -> int:
    lo, hi = 0, len(items) - 1
    while lo <= hi:
        mid = lo + (hi - lo) // 2
        if items[mid] == target:
            return mid
        if items[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1


def lower_bound(items: Sequence[Any], target: Any) -> int:
    """Return leftmost insertion index preserving sorted order."""
    lo, hi = 0, len(items)
    while lo < hi:
        mid = lo + (hi - lo) // 2
        if items[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def jump_search(items: Sequence[Any], target: Any) -> int:
    n = len(items)
    if n == 0:
        return -1
    step = max(1, math.isqrt(n))
    prev = 0
    while prev < n and items[min(prev + step, n) - 1] < target:
        prev += step
    end = min(prev + step, n)
    for idx in range(prev, end):
        if items[idx] == target:
            return idx
        if items[idx] > target:
            break
    return -1


def exponential_search(items: Sequence[Any], target: Any) -> int:
    n = len(items)
    if n == 0:
        return -1
    if items[0] == target:
        return 0
    bound = 1
    while bound < n and items[bound] < target:
        bound *= 2
    lo = bound // 2
    hi = min(bound, n - 1)
    while lo <= hi:
        mid = lo + (hi - lo) // 2
        if items[mid] == target:
            return mid
        if items[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1


def run_experiment() -> dict:
    data = list(range(0, 100_000, 2))
    target = 84_320
    results = {
        "linear": linear_search(data, target),
        "binary": binary_search(data, target),
        "jump": jump_search(data, target),
        "exponential": exponential_search(data, target),
    }
    return build_result(
        task_id="AL-001",
        title=str(EXPERIMENT_META["title"]),
        parameters={"array_size": len(data), "target": target},
        metrics={
            "found_index": results["binary"],
            "all_methods_agree": len(set(results.values())) == 1 and results["binary"] >= 0,
            "lower_bound_missing_target": lower_bound(data, target + 1),
        },
        observations=[
            "All four search implementations returned the exact same index on the sorted corpus.",
            "Lower-bound binary search locates the precise insertion point even for absent values.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
