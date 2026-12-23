"""Memory management: __slots__ layout, weak references, reference counts, and GC cycles."""

from __future__ import annotations

import gc
import sys
import tracemalloc
import weakref

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-005",
    "title": "Memory Management & __slots__",
    "category": "python_internals",
    "problem_statement": (
        "Quantify Python object overhead differences between standard __dict__ classes "
        "and __slots__ classes, and demonstrate weak references and cyclic garbage collection."
    ),
    "explanation": (
        "Standard Python instances allocate a per-object attribute hash table (__dict__). "
        "Declaring __slots__ reserves fixed pointer offsets on the instance struct directly, "
        "cutting memory dramatically at scale. Weakrefs avoid keeping cache entries alive "
        "when owners drop references, while gc.collect() breaks reference cycles."
    ),
    "time_complexity": "O(n) allocation; O(1) slot attribute access",
    "space_complexity": "Saves per-instance __dict__ table (~100+ bytes per object)",
    "applications": [
        "High-cardinality AST nodes, points, and telemetry records",
        "WeakValueDictionary caches preventing memory leaks",
        "Diagnosing cyclic leaks with tracemalloc and gc",
    ],
    "limitations": [
        "__slots__ classes disallow dynamic attributes unless '__dict__' is explicitly listed.",
        "sys.getsizeof() is shallow; tracemalloc captures nested __dict__ allocations accurately.",
    ],
    "example_input": "Allocate 20,000 RegularRecord vs SlottedRecord instances",
    "example_output": "slotted heap allocation markedly lower than dict-backed instances",
}


class RegularRecord:
    def __init__(self, x: int, y: int, z: int) -> None:
        self.x = x
        self.y = y
        self.z = z


class SlottedRecord:
    __slots__ = ("x", "y", "z")

    def __init__(self, x: int, y: int, z: int) -> None:
        self.x = x
        self.y = y
        self.z = z


class _CyclicNode:
    def __init__(self, name: str) -> None:
        self.name = name
        self.peer: _CyclicNode | None = None


def measure_allocation_bytes(cls: type, count: int) -> int:
    gc.collect()
    tracemalloc.start()
    try:
        items = [cls(i, i + 1, i + 2) for i in range(count)]
        current, _ = tracemalloc.get_traced_memory()
        _ = len(items)
        return current
    finally:
        tracemalloc.stop()


def demonstrate_weakref_and_cycle() -> tuple[bool, int]:
    obj = _CyclicNode("ephemeral")
    ref = weakref.ref(obj)
    assert ref() is obj
    del obj
    gc.collect()
    weak_cleared = ref() is None

    a = _CyclicNode("a")
    b = _CyclicNode("b")
    a.peer = b
    b.peer = a
    a_ref = weakref.ref(a)
    del a, b
    collected = gc.collect()
    assert a_ref() is None
    return weak_cleared, collected


def run_experiment() -> dict:
    count = 20_000
    reg_bytes = measure_allocation_bytes(RegularRecord, count)
    slot_bytes = measure_allocation_bytes(SlottedRecord, count)
    savings_pct = round(((reg_bytes - slot_bytes) / reg_bytes) * 100.0, 1) if reg_bytes else 0.0
    weak_cleared, gc_collected = demonstrate_weakref_and_cycle()

    return build_result(
        task_id="PI-005",
        title=str(EXPERIMENT_META["title"]),
        parameters={"instances": count},
        metrics={
            "regular_kb": round(reg_bytes / 1024.0, 1),
            "slotted_kb": round(slot_bytes / 1024.0, 1),
            "memory_savings_pct": savings_pct,
            "regular_shallow_bytes": sys.getsizeof(RegularRecord(1, 2, 3)),
            "slotted_shallow_bytes": sys.getsizeof(SlottedRecord(1, 2, 3)),
            "weakref_cleared": weak_cleared,
            "gc_objects_collected": gc_collected,
        },
        observations=[
            f"__slots__ reduced traced heap allocation for {count:,} objects by {savings_pct}%.",
            "Cyclic references were reclaimed by CPython's generational garbage collector.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
