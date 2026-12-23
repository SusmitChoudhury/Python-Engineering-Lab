"""Fixed-slot sliding-window packet reorder ring buffer."""

from __future__ import annotations

from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-017",
    "title": "Packet Reorder Ring Buffer",
    "category": "systems_networking",
    "problem_statement": (
        "Reassemble out-of-order sequenced packets into strict contiguous order using a "
        "fixed-capacity circular buffer while ignoring duplicates and stale packets."
    ),
    "explanation": (
        "The ring maintains expected sequence next_seq mapped onto slot (seq % capacity). "
        "Packets with seq < next_seq are dropped as stale, seq >= next_seq + capacity overflow "
        "the window, duplicates are ignored, and contiguous arrivals drain consecutively."
    ),
    "time_complexity": "O(1) amortized per pushed packet",
    "space_complexity": "O(capacity) fixed ring slots",
    "applications": [
        "UDP media jitter and reorder buffers",
        "TCP receive-window reassembly queues",
        "Reliable datagram telemetry collectors",
    ],
    "limitations": [
        "Uses unbounded Python ints instead of modular 32-bit sequence wraparound.",
        "Does not trigger gap-timeout skipping when a packet is permanently lost.",
    ],
    "example_input": "capacity=4, arrival seqs=[2, 0, 1, 1, 3]",
    "example_output": "emitted in strict order [0, 1, 2, 3] with 1 duplicate dropped",
}


class RingPacketBuffer:
    """Fixed-capacity circular buffer emitting contiguous sequenced payloads."""

    def __init__(self, capacity: int, start_seq: int = 0) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self.next_seq = start_seq
        self._slots: list[str | None] = [None] * capacity
        self._seqs: list[int | None] = [None] * capacity
        self.duplicates = 0
        self.dropped_overflow = 0
        self.dropped_stale = 0

    def push(self, seq: int, payload: str) -> list[tuple[int, str]]:
        if seq < self.next_seq:
            self.dropped_stale += 1
            return []
        if seq >= self.next_seq + self.capacity:
            self.dropped_overflow += 1
            return []
        slot = seq % self.capacity
        if self._seqs[slot] == seq:
            self.duplicates += 1
            return []
        self._seqs[slot] = seq
        self._slots[slot] = payload

        emitted: list[tuple[int, str]] = []
        while True:
            head = self.next_seq % self.capacity
            if self._seqs[head] != self.next_seq:
                break
            value = self._slots[head]
            assert value is not None
            emitted.append((self.next_seq, value))
            self._seqs[head] = None
            self._slots[head] = None
            self.next_seq += 1
        return emitted


def run_experiment() -> dict[str, Any]:
    buf = RingPacketBuffer(capacity=4, start_seq=0)
    arrivals = [(2, "p2"), (0, "p0"), (2, "p2-dup"), (10, "too-far"), (1, "p1"), (0, "stale"), (3, "p3")]
    delivered: list[tuple[int, str]] = []
    for seq, data in arrivals:
        delivered.extend(buf.push(seq, data))
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"capacity": 4, "arrival_count": len(arrivals)},
        metrics={
            "delivered_order": [seq for seq, _ in delivered],
            "duplicates_ignored": buf.duplicates,
            "stale_dropped": buf.dropped_stale,
            "overflow_dropped": buf.dropped_overflow,
            "next_expected_seq": buf.next_seq,
        },
        observations=[
            "Arrival of seq=1 drained both seq=1 and buffered seq=2 immediately.",
            "Duplicate, stale, and out-of-window packets were filtered without corrupting slots.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
