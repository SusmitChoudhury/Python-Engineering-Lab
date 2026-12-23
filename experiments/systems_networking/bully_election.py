"""Bully distributed leader election algorithm simulator."""

from __future__ import annotations

from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-021",
    "title": "Bully Leader Election",
    "category": "systems_networking",
    "problem_statement": (
        "Elect the highest-ID surviving node as coordinator after a leader crash using the "
        "classic Garcia-Molina bully algorithm while counting exchanged control messages."
    ),
    "explanation": (
        "An initiator sends ELECTION to every node with a higher ID. If any alive higher "
        "node replies OK, it takes over and starts its own election recursively until the "
        "highest alive node receives zero OK responses and broadcasts COORDINATOR to all lower nodes."
    ),
    "time_complexity": "O(n^2) worst-case messages when lowest ID initiates",
    "space_complexity": "O(n) node liveness table and election trace",
    "applications": [
        "Distributed systems education on coordinator election",
        "Legacy small-cluster primary failover protocols",
        "Message-complexity comparison against Ring and Raft elections",
    ],
    "limitations": [
        "Assumes synchronous failure detection; network partitions cause split-brain leaders.",
        "Not suitable for large clusters due to O(n^2) message storms.",
    ],
    "example_input": "nodes=[1,2,3,4,5], failed={5}, initiator=2",
    "example_output": "leader=4, coordinator broadcasts sent to [1,2,3]",
}


def run_bully_election(
    node_ids: list[int], failed_ids: set[int], initiator: int
) -> dict[str, Any]:
    """Simulate a Bully election triggered by initiator among alive nodes."""
    ordered = sorted(set(node_ids))
    alive = [nid for nid in ordered if nid not in failed_ids]
    if initiator not in alive:
        raise ValueError(f"Initiator {initiator} is not alive")

    messages = 0
    rounds: list[dict[str, Any]] = []
    queue = [initiator]
    started: set[int] = set()

    while queue:
        current = queue.pop(0)
        if current in started:
            continue
        started.add(current)
        higher_targets = [nid for nid in ordered if nid > current]
        higher_alive = [nid for nid in higher_targets if nid in alive]
        messages += len(higher_targets)  # ELECTION messages
        messages += len(higher_alive)  # OK replies
        rounds.append(
            {
                "candidate": current,
                "election_sent_to": higher_targets,
                "ok_from": higher_alive,
            }
        )
        for responder in higher_alive:
            if responder not in started:
                queue.append(responder)

    leader = max(alive)
    lower_alive = [nid for nid in alive if nid < leader]
    messages += len(lower_alive)  # COORDINATOR broadcasts
    return {
        "leader": leader,
        "message_count": messages,
        "rounds": rounds,
        "coordinator_notified": lower_alive,
    }


def run_experiment() -> dict[str, Any]:
    result = run_bully_election([1, 2, 3, 4, 5], failed_ids={5}, initiator=2)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"nodes": [1, 2, 3, 4, 5], "failed": [5], "initiator": 2},
        metrics=result,
        observations=[
            "Node 4 won election after node 5 failed to respond to ELECTION messages.",
            "Lower nodes cascaded ELECTION/OK exchanges before node 4 broadcast COORDINATOR.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
