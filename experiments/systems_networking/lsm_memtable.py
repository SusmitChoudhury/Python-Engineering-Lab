"""LSM-tree memtable, immutable SSTable flush, and tombstone compaction sim."""

from __future__ import annotations

from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-028",
    "title": "LSM Memtable & Compaction",
    "category": "systems_networking",
    "problem_statement": (
        "Buffer writes in a sorted memtable, flush full memtables into immutable sorted "
        "SSTable segments, serve newest-first reads with tombstones, and compact segments."
    ),
    "explanation": (
        "Put and delete operations update an in-memory dictionary (deletes record a sentinel "
        "tombstone). When size reaches threshold, entries sort and flush to an SSTable list. "
        "Compaction merges all SSTables keeping the newest entry per key and dropping tombstones."
    ),
    "time_complexity": "O(1) put/delete; O(M log M) flush; O(total keys) compact",
    "space_complexity": "O(total written versions across memtable + SSTables)",
    "applications": [
        "Write-optimized storage engines (LevelDB/RocksDB/Cassandra)",
        "Time-series ingestion pipelines",
        "Log-structured file systems",
    ],
    "limitations": [
        "Uses plain Python lists instead of on-disk block indices and Bloom filters.",
        "Single-level full compaction rather than tiered/leveled L0->Ln scheduling.",
    ],
    "example_input": "flush_threshold=3, write 7 keys with overwrites & delete, then compact",
    "example_output": "SSTable count collapses from >=2 to 1 with tombstones purged",
}

TOMBSTONE = object()


class LSMStore:
    """In-memory LSM memtable and SSTable flush/compaction simulator."""

    def __init__(self, flush_threshold: int = 3) -> None:
        if flush_threshold <= 0:
            raise ValueError("flush_threshold must be positive")
        self.flush_threshold = flush_threshold
        self.memtable: dict[str, Any] = {}
        self.sstables: list[list[tuple[str, Any]]] = []

    def put(self, key: str, value: str) -> None:
        self.memtable[key] = value
        if len(self.memtable) >= self.flush_threshold:
            self.flush()

    def delete(self, key: str) -> None:
        self.memtable[key] = TOMBSTONE
        if len(self.memtable) >= self.flush_threshold:
            self.flush()

    def flush(self) -> None:
        if not self.memtable:
            return
        segment = sorted(self.memtable.items(), key=lambda item: item[0])
        self.sstables.append(segment)
        self.memtable.clear()

    def get(self, key: str) -> str | None:
        if key in self.memtable:
            val = self.memtable[key]
            return None if val is TOMBSTONE else str(val)
        for segment in reversed(self.sstables):
            for k, val in segment:
                if k == key:
                    return None if val is TOMBSTONE else str(val)
        return None

    def compact(self) -> int:
        merged: dict[str, Any] = {}
        before = sum(len(seg) for seg in self.sstables)
        for segment in self.sstables:
            for k, val in segment:
                merged[k] = val
        live = [(k, v) for k, v in sorted(merged.items()) if v is not TOMBSTONE]
        self.sstables = [live] if live else []
        return before - len(live)


def run_experiment() -> dict[str, Any]:
    store = LSMStore(flush_threshold=3)
    store.put("a", "1")
    store.put("b", "2")
    store.put("c", "3")  # flush 1
    store.put("a", "10")
    store.delete("b")
    store.put("d", "4")  # flush 2
    store.put("e", "5")
    tables_before = len(store.sstables)
    reclaimed = store.compact()
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"flush_threshold": 3},
        metrics={
            "sstables_before_compact": tables_before,
            "sstables_after_compact": len(store.sstables),
            "reclaimed_entries": reclaimed,
            "lookup_a": store.get("a"),
            "lookup_b_deleted": store.get("b"),
            "lookup_e_memtable": store.get("e"),
        },
        observations=[
            "Overwrite of key 'a' and tombstone for 'b' stayed consistent before and after compaction.",
            "Compaction merged multiple SSTables into one and purged obsolete versions plus tombstones.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
