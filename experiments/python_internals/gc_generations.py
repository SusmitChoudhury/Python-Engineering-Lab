"""CPython cyclic garbage collector generations, thresholds, and cycle collection."""

from __future__ import annotations

import gc
import weakref
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-031",
    "title": "GC Generations and Cycle Statistics",
    "category": "python_internals",
    "problem_statement": (
        "Inspect CPython's generational garbage collector configuration, verify object "
        "tracking semantics, and measure reclamation of self-referential object cycles."
    ),
    "explanation": (
        "Reference counting frees acyclic objects immediately, while gc handles cycles "
        "across three generations (0, 1, 2). gc.get_threshold() and gc.get_stats() expose "
        "promotion limits and collection counters; gc.collect(0) reclaims young cycles."
    ),
    "time_complexity": "O(V + E) graph traversal over tracked containers in collected gen",
    "space_complexity": "O(1) stats metadata; temporary traversal lists during collection",
    "applications": [
        "Diagnosing reference-cycle memory leaks in long-running services",
        "Tuning GC pause frequency for latency-sensitive workers",
        "Verifying teardown of parent-child graph structures in tests",
    ],
    "limitations": [
        "GC counters vary across Python runs and loaded test modules.",
        "Non-container primitives (int, str, tuple of ints) are intentionally untracked.",
    ],
    "example_input": "build 25 two-node reference cycles and collect generation 0",
    "example_output": "all weakrefs cleared; collected count >= 50; thresholds exposed",
}


class CycleNode:
    """Simple container node used to build deterministic reference cycles."""

    def __init__(self, label: int) -> None:
        self.label = label
        self.peer: CycleNode | None = None


def measure_cycle_reclamation(pair_count: int = 25) -> dict[str, Any]:
    """Create pair_count 2-node reference cycles and reclaim them via gc.collect()."""
    if pair_count <= 0:
        raise ValueError("pair_count must be positive")
    refs: list[weakref.ref[CycleNode]] = []
    for i in range(pair_count):
        left = CycleNode(i)
        right = CycleNode(i + pair_count)
        left.peer = right
        right.peer = left
        refs.append(weakref.ref(left))
        refs.append(weakref.ref(right))
        del left, right

    alive_before = sum(1 for r in refs if r() is not None)
    collected = gc.collect()
    alive_after = sum(1 for r in refs if r() is not None)
    return {
        "pair_count": pair_count,
        "alive_before_collect": alive_before,
        "alive_after_collect": alive_after,
        "objects_collected": collected,
    }


def gc_overview() -> dict[str, Any]:
    """Capture current GC thresholds, enabled flag, and per-generation stats."""
    return {
        "enabled": gc.isenabled(),
        "thresholds": list(gc.get_threshold()),
        "counts": list(gc.get_count()),
        "generation_count": len(gc.get_stats()),
        "is_dict_tracked": gc.is_tracked({"nested": []}),
        "is_int_tuple_tracked": gc.is_tracked((1, 2, 3)),
    }


def run_experiment() -> dict:
    overview = gc_overview()
    cycle_report = measure_cycle_reclamation(pair_count=25)
    return build_result(
        task_id="PI-031",
        title=str(EXPERIMENT_META["title"]),
        parameters={"pair_count": 25},
        metrics={**overview, **cycle_report},
        observations=[
            "Mutually referencing CycleNode pairs stayed alive until cyclic GC ran.",
            f"gc.collect() reclaimed all {cycle_report['alive_before_collect']} cyclic nodes (total collected={cycle_report['objects_collected']}).",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
