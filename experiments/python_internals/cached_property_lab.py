"""Lazy memoization and explicit invalidation using functools.cached_property."""

from __future__ import annotations

import math
from functools import cached_property

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-017",
    "title": "cached_property and Invalidation Semantics",
    "category": "python_internals",
    "problem_statement": (
        "Compute an expensive derived metric lazily at most once per object state "
        "and invalidate cached entries safely when underlying source data mutates."
    ),
    "explanation": (
        "cached_property is a non-data descriptor: on first access it stores the computed "
        "value in the instance __dict__ under the same attribute name. Subsequent reads "
        "hit __dict__ directly at C speed until del instance.attr removes the entry."
    ),
    "time_complexity": "O(N) on first compute/recompute; O(1) on cached reads",
    "space_complexity": "O(1) cached scalar slot in instance __dict__",
    "applications": [
        "Lazy summary statistics on dataset wrapper objects",
        "Deferred parsing of config blobs or compiled schemas",
        "Derived graph or matrix metrics invalidated on mutation",
    ],
    "limitations": [
        "Requires an instance __dict__; incompatible with pure __slots__ classes.",
        "Not thread-safe in Python 3.12+ (lock was removed to avoid contention).",
    ],
    "example_input": "Dataset([2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0])",
    "example_output": "computations=1 across repeated reads; 2 after append + del invalidation",
}


class StatisticalSeries:
    """Series object tracking cached_property recomputation count."""

    def __init__(self, values: list[float]) -> None:
        self._values = list(values)
        self.compute_count = 0

    @cached_property
    def summary(self) -> dict[str, float]:
        self.compute_count += 1
        n = len(self._values)
        if n == 0:
            return {"count": 0.0, "mean": 0.0, "std": 0.0}
        mean = sum(self._values) / n
        variance = sum((x - mean) ** 2 for x in self._values) / n
        return {"count": float(n), "mean": round(mean, 4), "std": round(math.sqrt(variance), 4)}

    def append(self, value: float) -> None:
        self._values.append(value)
        self.__dict__.pop("summary", None)


def run_experiment() -> dict:
    series = StatisticalSeries([2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0])
    first = series.summary
    second = series.summary
    hits_before_mutation = series.compute_count
    in_instance_dict = "summary" in series.__dict__

    series.append(13.0)
    evicted_on_append = "summary" not in series.__dict__
    updated = series.summary
    return build_result(
        task_id="PI-017",
        title=str(EXPERIMENT_META["title"]),
        parameters={"initial_len": 8, "appended_value": 13.0},
        metrics={
            "initial_summary": first,
            "same_cached_object": first is second,
            "computes_after_two_reads": hits_before_mutation,
            "stored_in_dict": in_instance_dict,
            "evicted_on_append": evicted_on_append,
            "updated_summary": updated,
            "total_computes": series.compute_count,
        },
        observations=[
            "Repeated reads returned the exact same dict stored in instance __dict__ without recomputing.",
            "Mutation popped 'summary' from __dict__, forcing one clean recomputation on next access.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
