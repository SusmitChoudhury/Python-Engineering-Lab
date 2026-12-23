"""Log-structured key-value segment compaction with tombstones and newest-wins merge."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-028",
    "title": "Log-Structured Segment Compaction",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Reclaim stale overwrites and deleted tombstone markers across immutable "
        "SSTable-like segments via ordered multi-segment compaction."
    ),
    "explanation": (
        "Segments are ordered oldest-to-newest. Compaction replays entries sequentially, "
        "letting newer puts or TOMBSTONE markers override older values, then strips tombstones "
        "when merging down to the base level."
    ),
    "time_complexity": "O(total records across segments + K log K)",
    "space_complexity": "O(unique live keys)",
    "applications": [
        "LSM-tree background storage compaction",
        "Event-log snapshot materialization",
        "Reducing read amplification across segments",
    ],
    "limitations": [
        "Dropping tombstones is safe only when compacting all segments down to the oldest base.",
        "Assumes all keys fit in memory during merge.",
    ],
    "example_input": "3 immutable segments with overwrites and 2 deletions",
    "example_output": "1 compacted sorted segment with stale entries and tombstones reclaimed",
}

TOMBSTONE = "__TOMBSTONE__"


def compact_segments(segments: list[list[tuple[str, str]]], *, drop_tombstones: bool = True) -> list[tuple[str, str]]:
    latest: dict[str, str] = {}
    for seg in segments:
        for key, val in seg:
            latest[key] = val
    if drop_tombstones:
        return sorted((k, v) for k, v in latest.items() if v != TOMBSTONE)
    return sorted(latest.items())


def run_experiment() -> dict:
    seg1 = [("a", "1"), ("b", "1"), ("c", "1"), ("d", "1")]
    seg2 = [("b", "2"), ("c", TOMBSTONE), ("e", "2")]
    seg3 = [("a", "3"), ("d", TOMBSTONE), ("f", "3")]
    raw_total = len(seg1) + len(seg2) + len(seg3)
    compacted = compact_segments([seg1, seg2, seg3], drop_tombstones=True)

    return build_result(
        task_id="TN-028",
        title=str(EXPERIMENT_META["title"]),
        parameters={"segments": 3, "raw_entries": raw_total},
        metrics={
            "compacted_entries": len(compacted),
            "reclaimed_entries": raw_total - len(compacted),
            "compacted_keys": [k for k, _ in compacted],
            "latest_a_value": dict(compacted).get("a"),
        },
        observations=[
            f"Compaction shrank {raw_total} segment records down to {len(compacted)} live sorted keys.",
            "Tombstones cleanly removed deleted keys 'c' and 'd' from the compacted base segment.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
