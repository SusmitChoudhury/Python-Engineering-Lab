"""Append-only Event Sourcing log with snapshot creation and deterministic replay."""

from __future__ import annotations

from dataclasses import dataclass

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-017",
    "title": "Event Sourcing & Snapshot Replay",
    "category": "software_architecture",
    "problem_statement": (
        "Derive current aggregate state solely by replaying immutable domain events "
        "and accelerate rebuilds by folding only tail events after a periodic snapshot."
    ),
    "explanation": (
        "EventStore appends sequenced events per stream. Full replay folds events from "
        "index 0; snapshot replay starts at a saved (version, qty) checkpoint and folds "
        "only events with version > snapshot_version, yielding identical state in fewer steps."
    ),
    "time_complexity": "O(n) full replay; O(n - s) tail replay from snapshot s",
    "space_complexity": "O(n) event log history",
    "applications": [
        "Accounting ledgers, inventory audits, and Git-like history reconstruction",
        "Time-travel debugging to inspect state as of any prior version",
        "Building new retroactive read projections from historical facts",
    ],
    "limitations": [
        "Event schema evolution requires upcasters for old event payloads.",
        "GDPR erasure and unbounded log growth need compaction or crypto-shredding.",
    ],
    "example_input": "5 inventory events with snapshot at version 3",
    "example_output": "full_qty == snapshot_qty == 18, replayed_from_snapshot=2",
}


@dataclass(frozen=True, slots=True)
class InventoryEvent:
    version: int
    delta: int
    reason: str


@dataclass(frozen=True, slots=True)
class Snapshot:
    version: int
    quantity: int


class InventoryLog:
    def __init__(self) -> None:
        self.events: list[InventoryEvent] = []

    def append(self, delta: int, reason: str) -> InventoryEvent:
        ev = InventoryEvent(version=len(self.events) + 1, delta=delta, reason=reason)
        self.events.append(ev)
        return ev

    def replay(self, snapshot: Snapshot | None = None, up_to: int | None = None) -> tuple[int, int]:
        qty = snapshot.quantity if snapshot else 0
        start_ver = snapshot.version if snapshot else 0
        applied = 0
        for ev in self.events:
            if ev.version <= start_ver:
                continue
            if up_to is not None and ev.version > up_to:
                break
            qty += ev.delta
            applied += 1
        return qty, applied

    def take_snapshot(self, version: int) -> Snapshot:
        qty, _ = self.replay(up_to=version)
        return Snapshot(version=version, quantity=qty)


def run_experiment() -> dict:
    log = InventoryLog()
    for delta, reason in [(20, "restock"), (-5, "sale"), (-3, "sale"), (10, "restock"), (-4, "sale")]:
        log.append(delta, reason)
    snap = log.take_snapshot(version=3)
    full_qty, full_steps = log.replay()
    snap_qty, snap_steps = log.replay(snapshot=snap)
    hist_qty, _ = log.replay(up_to=2)

    return build_result(
        task_id="SA-017",
        title=EXPERIMENT_META["title"],
        parameters={"event_count": len(log.events), "snapshot_version": snap.version},
        metrics={
            "full_replay_qty": full_qty,
            "snapshot_replay_qty": snap_qty,
            "states_match": full_qty == snap_qty,
            "full_events_applied": full_steps,
            "snapshot_events_applied": snap_steps,
            "qty_at_version_2": hist_qty,
        },
        observations=[
            "Snapshot replay matched full replay identically while folding only tail events.",
            "Point-in-time query (up_to=2) reconstructed historical stock without extra tables.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
