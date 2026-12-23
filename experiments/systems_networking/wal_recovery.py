"""Write-Ahead Log (WAL) append, CRC integrity check, and crash replay."""

from __future__ import annotations

import json
import zlib
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-027",
    "title": "Write-Ahead Log Recovery",
    "category": "systems_networking",
    "problem_statement": (
        "Persist key-value mutations as checksummed append-only log records and replay them "
        "after a simulated crash while safely halting at truncated or corrupted tail entries."
    ),
    "explanation": (
        "Each WAL line stores a CRC32 checksum alongside a JSON payload containing LSN, "
        "operation (SET/DEL), key, and optional value. Recovery replays valid records in "
        "order, rebuilds in-memory state, and stops immediately if a checksum fails."
    ),
    "time_complexity": "O(1) append; O(n) replay over n log entries",
    "space_complexity": "O(n) serialized log entries",
    "applications": [
        "Relational database crash recovery (ARIES foundation)",
        "Durable key-value stores (RocksDB/etcd/SQLite WAL)",
        "Event-sourced state reconstruction",
    ],
    "limitations": [
        "In-memory line buffer simulates disk writes without OS fsync durability guarantees.",
        "Does not implement log compaction or fuzzy checkpointing.",
    ],
    "example_input": "SET a=1, SET b=2, DEL a, truncated tail record",
    "example_output": "recovered={'b': '2'}, corrupted_records_skipped=1",
}


class WriteAheadLog:
    """Append-only CRC32-framed WAL with deterministic crash replay."""

    def __init__(self) -> None:
        self.records: list[str] = []
        self._lsn = 0

    def _encode(self, payload: dict[str, Any]) -> str:
        body = json.dumps(payload, separators=(",", ":"), sort_keys=True)
        crc = zlib.crc32(body.encode("utf-8")) & 0xFFFFFFFF
        return f"{crc:08x}|{body}"

    def append_set(self, key: str, value: str) -> int:
        self._lsn += 1
        self.records.append(self._encode({"lsn": self._lsn, "op": "SET", "k": key, "v": value}))
        return self._lsn

    def append_delete(self, key: str) -> int:
        self._lsn += 1
        self.records.append(self._encode({"lsn": self._lsn, "op": "DEL", "k": key}))
        return self._lsn

    @staticmethod
    def replay(lines: list[str]) -> tuple[dict[str, str], int, bool]:
        state: dict[str, str] = {}
        replayed = 0
        corrupted = False
        for line in lines:
            if "|" not in line:
                corrupted = True
                break
            crc_hex, body = line.split("|", 1)
            expected = zlib.crc32(body.encode("utf-8")) & 0xFFFFFFFF
            try:
                recorded = int(crc_hex, 16)
            except ValueError:
                corrupted = True
                break
            if recorded != expected:
                corrupted = True
                break
            entry = json.loads(body)
            if entry["op"] == "SET":
                state[str(entry["k"])] = str(entry["v"])
            elif entry["op"] == "DEL":
                state.pop(str(entry["k"]), None)
            replayed += 1
        return (state, replayed, corrupted)


def run_experiment() -> dict[str, Any]:
    wal = WriteAheadLog()
    wal.append_set("user:1", "alice")
    wal.append_set("user:2", "bob")
    wal.append_set("user:1", "alice-v2")
    wal.append_delete("user:2")
    torn_tail = [*wal.records, 'deadbeef|{"lsn":5,"op":"SET","k":"user:3","v":"par']
    state, replayed, hit_corruption = WriteAheadLog.replay(torn_tail)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"valid_records": len(wal.records), "injected_torn_tail": True},
        metrics={
            "recovered_state": state,
            "replayed_count": replayed,
            "corruption_detected": hit_corruption,
        },
        observations=[
            "Replay rebuilt the exact committed state {'user:1': 'alice-v2'} despite DELETE.",
            "The torn tail record failed CRC32 verification and halted replay cleanly.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
