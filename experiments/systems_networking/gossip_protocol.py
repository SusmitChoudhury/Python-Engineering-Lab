"""Epidemic push-gossip convergence simulator."""

from __future__ import annotations

import random
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-024",
    "title": "Push-Gossip Convergence Sim",
    "category": "systems_networking",
    "problem_statement": (
        "Simulate rumor dissemination across a cluster using synchronous rounds of "
        "random push-gossip and track infected node counts until full convergence."
    ),
    "explanation": (
        "Starting with one informed seed node, each informed node picks fanout random "
        "peers every round and pushes the rumor. Because infection grows roughly exponentially "
        "early on, convergence takes O(log N) rounds with strong fault tolerance."
    ),
    "time_complexity": "O(R * N * fanout) across R rounds and N nodes",
    "space_complexity": "O(N) node state array",
    "applications": [
        "Cluster membership and failure dissemination (SWIM/Serf)",
        "Eventually consistent metadata broadcast",
        "Peer-to-peer block or route announcement",
    ],
    "limitations": [
        "Synchronous round model omits packet drops, stragglers, and message redundancy caps.",
        "Pure push gossip can waste tail messages once most nodes are already informed.",
    ],
    "example_input": "n_nodes=64, fanout=2, seed=42",
    "example_output": "full cluster convergence in ~6-8 rounds",
}


def simulate_push_gossip(
    n_nodes: int, *, fanout: int = 2, seed: int = 42, max_rounds: int = 50
) -> dict[str, Any]:
    """Run a deterministic synchronous push-gossip simulation."""
    if n_nodes < 2 or fanout < 1:
        raise ValueError("Require n_nodes >= 2 and fanout >= 1")
    rng = random.Random(seed)
    infected: set[int] = {0}
    counts = [1]
    messages_sent = 0
    rounds = 0

    while len(infected) < n_nodes and rounds < max_rounds:
        rounds += 1
        newly_infected: set[int] = set()
        for src in list(infected):
            for _ in range(fanout):
                target = rng.randrange(n_nodes)
                if target == src:
                    target = (target + 1) % n_nodes
                messages_sent += 1
                newly_infected.add(target)
        infected.update(newly_infected)
        counts.append(len(infected))

    return {
        "n_nodes": n_nodes,
        "fanout": fanout,
        "rounds_to_converge": rounds,
        "converged": len(infected) == n_nodes,
        "messages_sent": messages_sent,
        "infected_per_round": counts,
    }


def run_experiment() -> dict[str, Any]:
    res_f1 = simulate_push_gossip(64, fanout=1, seed=11)
    res_f2 = simulate_push_gossip(64, fanout=2, seed=11)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"n_nodes": 64, "seed": 11, "fanouts": [1, 2]},
        metrics={
            "fanout_1_rounds": res_f1["rounds_to_converge"],
            "fanout_2_rounds": res_f2["rounds_to_converge"],
            "fanout_2_messages": res_f2["messages_sent"],
            "fanout_2_curve": res_f2["infected_per_round"],
            "both_converged": res_f1["converged"] and res_f2["converged"],
        },
        observations=[
            "Raising fanout from 1 to 2 sharply reduced convergence rounds across 64 nodes.",
            "Exponential early growth transitioned into a short tail while hitting final stragglers.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
