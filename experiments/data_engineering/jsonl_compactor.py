"""Streaming JSONL log compactor and latest-record deduplicator."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-028",
    "title": "Streaming JSONL Compactor & Dedup",
    "category": "data_engineering",
    "problem_statement": (
        "Compact raw append-only JSONL event logs by skipping malformed lines, deduplicating "
        "by primary key while retaining the newest timestamp, and emitting canonical JSONL."
    ),
    "explanation": (
        "Streams lines incrementally without loading the entire raw file text into memory, "
        "validates JSON syntax, keeps the latest event per key in a compact index dict, "
        "and writes sorted deterministic JSONL output with byte-size reduction stats."
    ),
    "time_complexity": "O(n + k log k) for n raw lines and k unique keys",
    "space_complexity": "O(k) unique retained records",
    "applications": [
        "Log-structured file compaction before warehouse loading",
        "Cleaning corrupted webhook NDJSON drops",
        "Deduplicating retried API event dumps",
    ],
    "limitations": [
        "Keeping one dict per unique key still bounds cardinality to available RAM.",
        "Lexicographic timestamp comparison assumes normalized ISO-8601 UTC strings.",
    ],
    "example_input": "9 JSONL lines with duplicates, older revisions, and 1 malformed row",
    "example_output": "4 compacted unique canonical JSONL records",
}


def compact_jsonl(
    src_path: Path,
    dst_path: Path,
    key_field: str = "id",
    ts_field: str = "ts",
) -> dict[str, int]:
    """Stream src_path JSONL, deduplicate keeping newest ts per key, write dst_path."""
    latest: dict[str, tuple[str, dict[str, Any]]] = {}
    lines_read = 0
    malformed = 0
    with src_path.open("r", encoding="utf-8") as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if not line:
                continue
            lines_read += 1
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                malformed += 1
                continue
            if key_field not in obj or ts_field not in obj:
                malformed += 1
                continue
            key = str(obj[key_field])
            ts = str(obj[ts_field])
            if key not in latest or ts >= latest[key][0]:
                latest[key] = (ts, obj)

    dst_path.parent.mkdir(parents=True, exist_ok=True)
    with dst_path.open("w", encoding="utf-8") as out:
        for key in sorted(latest):
            out.write(json.dumps(latest[key][1], sort_keys=True, separators=(",", ":")) + "\n")

    return {
        "lines_read": lines_read,
        "malformed_skipped": malformed,
        "unique_written": len(latest),
        "raw_bytes": src_path.stat().st_size,
        "compacted_bytes": dst_path.stat().st_size,
    }


def run_experiment() -> dict:
    sample_lines = [
        '{"id":"a","ts":"2025-01-01T00:00:00Z","v":1}',
        '{"id":"b","ts":"2025-01-01T00:01:00Z","v":10}',
        '{"id":"a","ts":"2025-01-01T00:05:00Z","v":2}',
        '{"id":"a","ts":"2025-01-01T00:02:00Z","v":99}',
        "{corrupt-json",
        '{"id":"c","ts":"2025-01-01T00:03:00Z","v":5}',
        '{"id":"b","ts":"2025-01-01T00:06:00Z","v":12}',
        '{"id":"d","ts":"2025-01-01T00:04:00Z","v":7}',
        '{"id":"c","ts":"2025-01-01T00:03:00Z","v":5}',
    ]
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "raw.jsonl"
        dst = Path(tmp) / "compact.jsonl"
        src.write_text("\n".join(sample_lines) + "\n", encoding="utf-8")
        stats = compact_jsonl(src, dst)
    ratio = round(stats["compacted_bytes"] / max(stats["raw_bytes"], 1), 4)
    return build_result(
        task_id="DE-028",
        title=str(EXPERIMENT_META["title"]),
        parameters={"raw_lines": len(sample_lines)},
        metrics={**stats, "compression_ratio": ratio},
        observations=[
            f"Compacted {stats['lines_read']} raw lines into {stats['unique_written']} latest-revision records.",
            f"Skipped {stats['malformed_skipped']} malformed JSON line without halting the stream.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
