"""Lamport logical clock for total causal timestamp ordering."""

from __future__ import annotations

from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-023",
    "title": "Lamport Logical Clock",
    "category": "systems_networking",
    "problem_statement": (
        "Assign monotonically increasing scalar logical timestamps across distributed nodes "
        "without synchronized wall clocks so that causal predecessors always carry lower values."
    ),
    "explanation": (
        "On a local or send event a process sets C = C + 1. On receiving a timestamp t it "
        "sets C = max(C, t) + 1. Pairing (counter, node_id) breaks ties deterministically to "
        "yield a strict total order consistent with happens-before."
    ),
    "time_complexity": "O(1) per local, send, or receive event",
    "space_complexity": "O(1) per process",
    "applications": [
        "Distributed mutual exclusion (Lamport/Ricart-Agrawala)",
        "Deterministic log merging across cluster nodes",
        "Event sequencing when physical NTP clocks skew",
    ],
    "limitations": [
        "Scalar timestamps cannot prove causality in reverse (C(a) < C(b) does not imply a -> b).",
        "Cannot detect concurrent events without upgrading to vector clocks.",
    ],
    "example_input": "node A ticks (1), sends to B (max(0,1)+1=2), B sends to C (3)",
    "example_output": "strictly ordered (timestamp, node_id) tuples",
}


class LamportClock:
    """Scalar logical clock supporting tie-broken total event ordering."""

    def __init__(self, node_id: str, initial: int = 0) -> None:
        self.node_id = node_id
        self.counter = initial

    def tick(self) -> tuple[int, str]:
        self.counter += 1
        return (self.counter, self.node_id)

    def receive(self, incoming_ts: int) -> tuple[int, str]:
        self.counter = max(self.counter, incoming_ts) + 1
        return (self.counter, self.node_id)


def run_experiment() -> dict[str, Any]:
    a = LamportClock("node-a")
    b = LamportClock("node-b")
    c = LamportClock("node-c")

    events: dict[str, tuple[int, str]] = {}
    events["a_init"] = a.tick()
    events["b_local"] = b.tick()
    events["b_recv_a"] = b.receive(events["a_init"][0])
    events["c_recv_b"] = c.receive(events["b_recv_a"][0])
    events["a_later"] = a.tick()
    total_order = [name for name, _ in sorted(events.items(), key=lambda item: item[1])]

    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"nodes": ["node-a", "node-b", "node-c"]},
        metrics={
            "timestamps": {k: list(v) for k, v in events.items()},
            "total_order": total_order,
            "causal_chain_preserved": (
                events["a_init"][0] < events["b_recv_a"][0] < events["c_recv_b"][0]
            ),
        },
        observations=[
            "Every message receive advanced the receiver clock strictly past the sender timestamp.",
            "Tie-breaking with node_id turned partial ties into one unique total order.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
