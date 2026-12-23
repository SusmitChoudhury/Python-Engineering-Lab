"""Round-robin, smooth weighted round-robin, and least-connections load balancer."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-008",
    "title": "Load Balancer Strategies",
    "category": "systems_networking",
    "problem_statement": (
        "Select healthy upstream backends using round-robin, Nginx-style smooth weighted "
        "round-robin, or least-connections routing."
    ),
    "explanation": (
        "Round-robin cycles uniformly over healthy nodes. Smooth weighted round-robin adds "
        "effective weights each pick and subtracts total weight from the winner to avoid "
        "bursty streaks. Least-connections chooses the healthy node with the lowest active count."
    ),
    "time_complexity": "O(n) per pick over n backend nodes",
    "space_complexity": "O(n) backend state",
    "applications": [
        "Layer-7 reverse proxies and service meshes",
        "Heterogeneous worker fleet traffic splitting",
        "Long-lived RPC/WebSocket connection distribution",
    ],
    "limitations": [
        "Does not perform active health probing or latency-aware EWMA scoring.",
        "Single-process state assumes caller coordinates thread safety externally.",
    ],
    "example_input": "backends=[a(w=5), b(w=1), c(w=1)], picks=7",
    "example_output": "smooth weighted sequence interleaves a with b and c",
}


@dataclass
class Backend:
    name: str
    weight: int = 1
    active: int = 0
    healthy: bool = True
    current_weight: int = 0


class LoadBalancer:
    """In-memory backend selector supporting three standard routing policies."""

    def __init__(self, backends: list[Backend]) -> None:
        if not backends:
            raise ValueError("At least one backend is required")
        self.backends = backends
        self._rr_index = 0

    def _healthy(self) -> list[Backend]:
        healthy = [b for b in self.backends if b.healthy]
        if not healthy:
            raise RuntimeError("No healthy backends available")
        return healthy

    def pick_round_robin(self) -> str:
        healthy = self._healthy()
        chosen = healthy[self._rr_index % len(healthy)]
        self._rr_index += 1
        return chosen.name

    def pick_weighted(self) -> str:
        healthy = self._healthy()
        total_weight = sum(b.weight for b in healthy)
        for backend in healthy:
            backend.current_weight += backend.weight
        chosen = max(healthy, key=lambda b: b.current_weight)
        chosen.current_weight -= total_weight
        return chosen.name

    def pick_least_connections(self, *, acquire: bool = True) -> str:
        healthy = self._healthy()
        chosen = min(healthy, key=lambda b: (b.active, -b.weight, b.name))
        if acquire:
            chosen.active += 1
        return chosen.name

    def release(self, name: str) -> None:
        for backend in self.backends:
            if backend.name == name:
                backend.active = max(0, backend.active - 1)
                return
        raise KeyError(f"Unknown backend: {name}")


def run_experiment() -> dict[str, Any]:
    lb = LoadBalancer([Backend("api-a", weight=5), Backend("api-b", weight=1), Backend("api-c", weight=1)])
    rr = [lb.pick_round_robin() for _ in range(6)]
    swrr = [lb.pick_weighted() for _ in range(7)]
    lc = [lb.pick_least_connections() for _ in range(6)]
    lb.release("api-b")
    next_lc = lb.pick_least_connections()
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"weights": {"api-a": 5, "api-b": 1, "api-c": 1}},
        metrics={
            "round_robin_6": rr,
            "smooth_weighted_7": swrr,
            "least_conn_6": lc,
            "after_release_api_b": next_lc,
            "weighted_counts": {name: swrr.count(name) for name in ("api-a", "api-b", "api-c")},
        },
        observations=[
            "Smooth weighted round-robin emitted api-a 5 times without putting all 5 consecutively.",
            "Releasing api-b caused least-connections to immediately send the next request there.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
