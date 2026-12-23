"""Dynamo-style R + W > N quorum read/write consistency simulator."""

from __future__ import annotations

from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-020",
    "title": "Dynamo Quorum Simulator",
    "category": "systems_networking",
    "problem_statement": (
        "Simulate replicated key-value writes and reads across N replicas under configurable "
        "write quorum W and read quorum R to demonstrate strict quorum overlap (R + W > N) "
        "versus sloppy/weak quorum staleness."
    ),
    "explanation": (
        "Each write assigns a monotonically increasing version and writes to a subset of "
        "replicas, succeeding only if >= W ack. Reads gather responses from >= R replicas "
        "and return the highest-version value. When R + W > N, pigeonhole intersection "
        "guarantees at least one replica holds the latest committed write."
    ),
    "time_complexity": "O(N) per simulated read or write",
    "space_complexity": "O(N * K) replica key-value stores",
    "applications": [
        "Distributed storage tuning (Dynamo/Cassandra/Riak)",
        "Availability vs consistency trade-off analysis",
        "Read-repair behavior demonstrations",
    ],
    "limitations": [
        "Single logical writer without vector clocks or concurrent write sibling merging.",
        "Assumes replica subsets are selected directly without network packet loss modeling.",
    ],
    "example_input": "N=5, W=3, R=3 (strict) vs W=2, R=2 (eventual/stale)",
    "example_output": "strict quorum always observes latest version; weak quorum can return stale",
}


class QuorumCluster:
    """Simplified N-replica versioned key-value store with R/W quorum checks."""

    def __init__(self, n_replicas: int, w_quorum: int, r_quorum: int) -> None:
        if not (1 <= w_quorum <= n_replicas and 1 <= r_quorum <= n_replicas):
            raise ValueError("W and R must be within [1, N]")
        self.n = n_replicas
        self.w = w_quorum
        self.r = r_quorum
        self._replicas: list[dict[str, tuple[int, str]]] = [{} for _ in range(n_replicas)]
        self._version = 0

    def is_strong_quorum(self) -> bool:
        return self.r + self.w > self.n

    def write(self, key: str, value: str, targets: list[int]) -> tuple[bool, int]:
        if len(set(targets)) < self.w:
            return (False, self._version)
        self._version += 1
        for idx in set(targets):
            if 0 <= idx < self.n:
                self._replicas[idx][key] = (self._version, value)
        return (True, self._version)

    def read(self, key: str, sources: list[int]) -> tuple[bool, int, str | None]:
        unique = [idx for idx in dict.fromkeys(sources) if 0 <= idx < self.n]
        if len(unique) < self.r:
            return (False, 0, None)
        records = [self._replicas[idx][key] for idx in unique if key in self._replicas[idx]]
        if not records:
            return (True, 0, None)
        version, value = max(records, key=lambda item: item[0])
        return (True, version, value)


def run_experiment() -> dict[str, Any]:
    strong = QuorumCluster(n_replicas=5, w_quorum=3, r_quorum=3)
    strong.write("cfg", "v1", [0, 1, 2, 3, 4])
    strong.write("cfg", "v2", [0, 1, 2])
    ok_s, ver_s, val_s = strong.read("cfg", [2, 3, 4])

    weak = QuorumCluster(n_replicas=5, w_quorum=2, r_quorum=2)
    weak.write("cfg", "v1", [0, 1, 2, 3, 4])
    weak.write("cfg", "v2", [0, 1])
    ok_w, ver_w, val_w = weak.read("cfg", [3, 4])

    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"N": 5, "strong_WR": [3, 3], "weak_WR": [2, 2]},
        metrics={
            "strong_overlap": strong.is_strong_quorum(),
            "strong_read": {"ok": ok_s, "version": ver_s, "value": val_s},
            "weak_overlap": weak.is_strong_quorum(),
            "weak_read": {"ok": ok_w, "version": ver_w, "value": val_w},
        },
        observations=[
            "With R=3, W=3, N=5, read set [2,3,4] overlapped write set [0,1,2] and returned v2.",
            "With R=2, W=2, N=5, disjoint read set [3,4] returned stale value v1.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
