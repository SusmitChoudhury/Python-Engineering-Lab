"""tracemalloc memory-retention guard harness for detecting unbounded leaks."""

from __future__ import annotations

import gc
import tracemalloc
from collections.abc import Callable
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-018",
    "title": "Memory Guard",
    "category": "testing_quality",
    "problem_statement": (
        "Measure retained Python heap bytes across repeated calls to a workload using "
        "tracemalloc and assert that growth stays beneath a configured budget."
    ),
    "explanation": (
        "Running a warmup pass first populates module caches and free-lists. Capturing "
        "tracemalloc current bytes before and after N measured iterations (with GC run) "
        "isolates retained leaks such as unbounded lists or global caches."
    ),
    "time_complexity": "O(iterations * workload_cost)",
    "space_complexity": "O(retained_allocations + tracemalloc_table)",
    "applications": [
        "Unit-testing caches and connection pools for eviction leaks",
        "Verifying long-running ETL loops release intermediate buffers",
        "Regression guards on memory-bounded stream processors",
    ],
    "limitations": [
        "tracemalloc sees Python-managed allocations, not raw C extension mallocs.",
        "Small budgets can flake due to internal interpreter caching.",
    ],
    "example_input": "Clean temporary allocation loop vs intentionally retained buffer",
    "example_output": "Retained delta bytes, peak bytes, and pass/fail leak verdict",
}


def measure_memory_delta(
    fn: Callable[[], Any],
    *,
    iterations: int = 20,
    warmup: int = 2,
    budget_bytes: int = 8192,
) -> dict[str, Any]:
    """Run fn repeatedly under tracemalloc and compare retained byte delta to budget."""
    for _ in range(warmup):
        fn()
    gc.collect()
    tracemalloc.start()
    try:
        before, _ = tracemalloc.get_traced_memory()
        for _ in range(iterations):
            fn()
        gc.collect()
        after, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    delta = after - before
    return {
        "delta_bytes": delta,
        "peak_bytes": peak,
        "budget_bytes": budget_bytes,
        "within_budget": delta <= budget_bytes,
    }


def run_experiment() -> dict:
    def clean_job() -> int:
        buf = list(range(500))
        return sum(buf)

    retained: list[list[int]] = []

    def leaky_job() -> int:
        buf = list(range(500))
        retained.append(buf)
        return len(retained)

    clean_res = measure_memory_delta(clean_job, iterations=20, budget_bytes=8192)
    leaky_res = measure_memory_delta(leaky_job, iterations=20, budget_bytes=8192)
    retained.clear()
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"iterations": 20, "warmup": 2, "budget_bytes": 8192},
        metrics={
            "clean_delta_bytes": clean_res["delta_bytes"],
            "clean_within_budget": clean_res["within_budget"],
            "leaky_delta_bytes": leaky_res["delta_bytes"],
            "leaky_within_budget": leaky_res["within_budget"],
        },
        observations=[
            f"Clean loop retained {clean_res['delta_bytes']} bytes (within budget={clean_res['within_budget']}).",
            f"Leaky loop retained {leaky_res['delta_bytes']} bytes and correctly tripped the guard.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
