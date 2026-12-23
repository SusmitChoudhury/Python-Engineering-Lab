"""Two-Phase Commit (2PC) prepare, commit, and abort coordinator simulator."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-026",
    "title": "Two-Phase Commit Coordinator",
    "category": "systems_networking",
    "problem_statement": (
        "Coordinate atomic transactions across multiple participants using prepare/vote "
        "followed by unanimous commit or rollback abort if any participant votes no."
    ),
    "explanation": (
        "Phase 1 asks every participant to prepare the transaction and vote YES/NO. "
        "Only if 100% vote YES does the coordinator log COMMIT and apply Phase 2 commits; "
        "any NO vote or unreachable node forces a global ABORT and rollback."
    ),
    "time_complexity": "O(P) messages per phase for P participants",
    "space_complexity": "O(P + T) participant logs across T transactions",
    "applications": [
        "Distributed relational XA transactions",
        "Cross-shard atomic transfer protocols",
        "Multi-service saga/commit contrast studies",
    ],
    "limitations": [
        "Blocking protocol: coordinator crash during prepared state holds participant locks.",
        "In-memory simulator omits durable fsync WAL recovery and network timeouts.",
    ],
    "example_input": "3 participants; tx1 all YES, tx2 participant B votes NO",
    "example_output": "tx1 COMMITTED on all; tx2 ABORTED and rolled back on all",
}


@dataclass
class Participant:
    name: str
    will_prepare: bool = True
    state: str = "IDLE"
    committed_txs: list[str] | None = None
    aborted_txs: list[str] | None = None

    def __post_init__(self) -> None:
        if self.committed_txs is None:
            self.committed_txs = []
        if self.aborted_txs is None:
            self.aborted_txs = []

    def prepare(self, _tx_id: str) -> bool:
        if self.will_prepare:
            self.state = "PREPARED"
            return True
        self.state = "ABORTED"
        return False

    def commit(self, tx_id: str) -> None:
        assert self.committed_txs is not None
        self.committed_txs.append(tx_id)
        self.state = "COMMITTED"

    def abort(self, tx_id: str) -> None:
        assert self.aborted_txs is not None
        self.aborted_txs.append(tx_id)
        self.state = "ABORTED"


class TwoPhaseCoordinator:
    """Synchronous Two-Phase Commit coordinator tracking decision history."""

    def __init__(self, participants: list[Participant]) -> None:
        if not participants:
            raise ValueError("At least one participant is required")
        self.participants = participants
        self.journal: list[tuple[str, str]] = []

    def execute(self, tx_id: str) -> str:
        votes = {p.name: p.prepare(tx_id) for p in self.participants}
        if all(votes.values()):
            decision = "COMMIT"
            self.journal.append((tx_id, decision))
            for p in self.participants:
                p.commit(tx_id)
        else:
            decision = "ABORT"
            self.journal.append((tx_id, decision))
            for p in self.participants:
                p.abort(tx_id)
        return decision


def run_experiment() -> dict[str, Any]:
    parts = [Participant("db-orders"), Participant("db-inventory"), Participant("db-ledger")]
    coord = TwoPhaseCoordinator(parts)
    tx1 = coord.execute("tx-001")
    parts[1].will_prepare = False
    tx2 = coord.execute("tx-002")
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"participants": [p.name for p in parts]},
        metrics={
            "tx_001_decision": tx1,
            "tx_002_decision": tx2,
            "committed_counts": {p.name: len(p.committed_txs or []) for p in parts},
            "aborted_counts": {p.name: len(p.aborted_txs or []) for p in parts},
            "consistent_commit_sets": all(
                p.committed_txs == parts[0].committed_txs for p in parts
            ),
        },
        observations=[
            "tx-001 committed atomically when all three participants voted YES.",
            "A single NO vote from db-inventory aborted tx-002 across every participant.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
