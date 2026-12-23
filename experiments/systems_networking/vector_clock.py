"""Vector clock causality tracker for happens-before vs concurrent events."""

from __future__ import annotations

from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-022",
    "title": "Vector Clock Causality",
    "category": "systems_networking",
    "problem_statement": (
        "Track partial causal ordering across distributed processes using vector clocks to "
        "distinguish happens-before, happens-after, equal, and concurrent event pairs."
    ),
    "explanation": (
        "Each node maintains a vector of logical counters indexed by process ID. Local "
        "events increment the node's own entry; receiving a message merges elementwise "
        "maxima before incrementing locally. Clock A < B iff A[i] <= B[i] for all i with "
        "at least one strict inequality."
    ),
    "time_complexity": "O(n) merge and comparison for n processes",
    "space_complexity": "O(n) vector entries per event",
    "applications": [
        "Conflict detection in Dynamo-style multi-leader replicas",
        "Distributed debugging and causal trace ordering",
        "Consistent snapshot algorithms (Chandy-Lamport context)",
    ],
    "limitations": [
        "Metadata grows linearly with the number of participating writers/processes.",
        "Without pruning/dotted version vectors, stale actor entries accumulate.",
    ],
    "example_input": "vc_a={A:2, B:1}, vc_b={A:1, B:2}",
    "example_output": "relation='concurrent'",
}


class VectorClock:
    """Immutable-snapshot-friendly vector clock supporting send/receive/compare."""

    def __init__(self, values: dict[str, int] | None = None) -> None:
        self.values: dict[str, int] = dict(values or {})

    def tick(self, node: str) -> VectorClock:
        self.values[node] = self.values.get(node, 0) + 1
        return self.snapshot()

    def merge(self, other: VectorClock, node: str) -> VectorClock:
        for key, val in other.values.items():
            if val > self.values.get(key, 0):
                self.values[key] = val
        self.values[node] = self.values.get(node, 0) + 1
        return self.snapshot()

    def snapshot(self) -> VectorClock:
        return VectorClock(self.values)

    def compare(self, other: VectorClock) -> str:
        keys = set(self.values) | set(other.values)
        less_or_eq = all(self.values.get(k, 0) <= other.values.get(k, 0) for k in keys)
        greater_or_eq = all(self.values.get(k, 0) >= other.values.get(k, 0) for k in keys)
        if less_or_eq and greater_or_eq:
            return "equal"
        if less_or_eq:
            return "before"
        if greater_or_eq:
            return "after"
        return "concurrent"


def run_experiment() -> dict[str, Any]:
    a = VectorClock()
    b = VectorClock()
    c = VectorClock()
    e_a1 = a.tick("A")
    e_b1 = b.merge(e_a1, "B")
    e_c1 = c.tick("C")
    e_a2 = a.tick("A")
    e_c2 = c.merge(e_b1, "C")
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"nodes": ["A", "B", "C"]},
        metrics={
            "snapshots": {
                "a1": e_a1.values,
                "b1": e_b1.values,
                "c1": e_c1.values,
                "a2": e_a2.values,
                "c2": e_c2.values,
            },
            "a1_vs_b1": e_a1.compare(e_b1),
            "b1_vs_c2": e_b1.compare(e_c2),
            "a2_vs_b1": e_a2.compare(e_b1),
            "a1_vs_c1": e_a1.compare(e_c1),
        },
        observations=[
            "Message passing established causal ordering a1 -> b1 -> c2.",
            "Independent local events a2 and b1 (and a1 and c1) were flagged concurrent.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
