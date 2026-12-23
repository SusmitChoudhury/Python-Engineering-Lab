"""Sweep-line interval merging, total coverage length, and peak concurrency count."""

from __future__ import annotations

from collections.abc import Sequence

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-029",
    "title": "Sweep Line Intervals & Peak Overlap",
    "category": "algorithms",
    "problem_statement": (
        "Coalesce overlapping intervals, measure total covered span, and determine the maximum "
        "number of simultaneously active intervals in O(n log n) time."
    ),
    "explanation": (
        "Interval merging sorts by start time and extends the tail interval whenever the next "
        "starts before or at the current end. Peak concurrency emits +1 start and -1 end events "
        "sorted with ends before starts on ties (half-open semantics) and scans running sum."
    ),
    "time_complexity": "O(n log n)",
    "space_complexity": "O(n)",
    "applications": [
        "Meeting-room and server concurrency capacity sizing",
        "Time-series uptime/downtime interval union metrics",
        "Memory-range and genomic coverage coalescing",
    ],
    "limitations": [
        "Peak overlap treats intervals as half-open [start, end) so back-to-back intervals do not clash.",
        "Merging treats touching closed intervals (end == next_start) as contiguous.",
    ],
    "example_input": "[(1,4),(2,5),(7,9),(3,6)]",
    "example_output": "merged=[(1,6),(7,9)], peak_overlap=3, coverage=7.0",
}

Interval = tuple[float, float]


def merge_intervals(intervals: Sequence[Interval]) -> list[Interval]:
    if not intervals:
        return []
    ordered = sorted(intervals, key=lambda iv: (iv[0], iv[1]))
    merged: list[Interval] = [ordered[0]]
    for start, end in ordered[1:]:
        prev_start, prev_end = merged[-1]
        if start <= prev_end:
            merged[-1] = (prev_start, max(prev_end, end))
        else:
            merged.append((start, end))
    return merged


def total_coverage(intervals: Sequence[Interval]) -> float:
    return sum(end - start for start, end in merge_intervals(intervals))


def peak_overlap(intervals: Sequence[Interval]) -> int:
    """Return max concurrent active intervals under half-open [start, end) semantics."""
    events: list[tuple[float, int]] = []
    for start, end in intervals:
        if start < end:
            events.append((start, 1))
            events.append((end, -1))
    # Sort ends (-1) before starts (+1) at equal timestamps.
    events.sort(key=lambda ev: (ev[0], ev[1]))
    active = best = 0
    for _, delta in events:
        active += delta
        if active > best:
            best = active
    return best


def run_experiment() -> dict:
    intervals: list[Interval] = [(1, 4), (2, 5), (3, 6), (6, 8), (7, 9), (11, 13)]
    merged = merge_intervals(intervals)
    return build_result(
        task_id="AL-029",
        title=str(EXPERIMENT_META["title"]),
        parameters={"interval_count": len(intervals)},
        metrics={
            "merged": [list(iv) for iv in merged],
            "total_coverage": total_coverage(intervals),
            "peak_overlap": peak_overlap(intervals),
        },
        observations=[
            "Sorting end events before start events handled back-to-back intervals (3,6) and (6,8).",
            "Merging collapsed 6 raw spans into 2 disjoint covered blocks.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
