"""Out-of-order streaming event reorderer using a bounded watermark buffer."""

from __future__ import annotations

import heapq

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-014",
    "title": "Watermark Event Reorder Buffer",
    "category": "data_engineering",
    "problem_statement": (
        "Emit out-of-order streaming events in non-decreasing event-time order while "
        "bounding buffer latency and isolating late events past allowed lateness."
    ),
    "explanation": (
        "Tracks max_seen_ts and sets watermark = max_seen_ts - allowed_lateness. Events "
        "arriving behind the current watermark are routed to a late-event side output; "
        "in-window events enter a min-heap flushed whenever event_ts <= watermark."
    ),
    "time_complexity": "O(n log k) where k is bounded buffer size",
    "space_complexity": "O(k) heap buffer plus side output",
    "applications": [
        "IoT telemetry and mobile event stream sorting",
        "Sliding window stream aggregations",
        "Dead-letter routing for stale late events",
    ],
    "limitations": [
        "Too small allowed_lateness increases dropped late events during network jitter.",
        "Too large allowed_lateness increases memory footprint and downstream latency.",
    ],
    "example_input": "11 events with jitter and 1 excessively late record",
    "example_output": "Monotonically ordered emitted stream plus 1 routed late event",
}


def reorder_events(
    events: list[tuple[int, str]],
    allowed_lateness: int = 3,
) -> tuple[list[tuple[int, str]], list[tuple[int, str]]]:
    """Reorder (event_ts, payload) stream with bounded watermark lateness."""
    heap: list[tuple[int, int, str]] = []
    emitted: list[tuple[int, str]] = []
    late: list[tuple[int, str]] = []
    max_ts: int | None = None
    watermark: int | None = None

    for seq, (ts, payload) in enumerate(events):
        if watermark is not None and ts < watermark:
            late.append((ts, payload))
            continue
        heapq.heappush(heap, (ts, seq, payload))
        if max_ts is None or ts > max_ts:
            max_ts = ts
            watermark = max_ts - allowed_lateness
        assert watermark is not None
        while heap and heap[0][0] <= watermark:
            out_ts, _, out_payload = heapq.heappop(heap)
            emitted.append((out_ts, out_payload))

    while heap:
        out_ts, _, out_payload = heapq.heappop(heap)
        emitted.append((out_ts, out_payload))
    return emitted, late


def run_experiment() -> dict:
    stream = [
        (5, "e1"),
        (3, "e2"),
        (4, "e3"),
        (8, "e4"),
        (6, "e5"),
        (2, "too_late"),
        (7, "e6"),
        (10, "e7"),
        (9, "e8"),
        (11, "e9"),
        (10, "e10"),
    ]
    emitted, late = reorder_events(stream, allowed_lateness=3)
    timestamps = [ts for ts, _ in emitted]
    is_monotonic = all(timestamps[i] <= timestamps[i + 1] for i in range(len(timestamps) - 1))
    return build_result(
        task_id="DE-014",
        title=str(EXPERIMENT_META["title"]),
        parameters={"input_events": len(stream), "allowed_lateness": 3},
        metrics={
            "emitted_count": len(emitted),
            "late_count": len(late),
            "emitted_monotonic": is_monotonic,
            "late_payloads": [p for _, p in late],
        },
        observations=[
            f"Restored strict event-time monotonicity for {len(emitted)} in-window events.",
            f"Side-routed {len(late)} event arriving behind the allowed watermark lag.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
