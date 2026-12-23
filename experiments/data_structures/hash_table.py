"""Open-addressing hash table with linear probing, tombstones, and dynamic resizing."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DS-006",
    "title": "Open-Addressing Hash Table",
    "category": "data_structures",
    "problem_statement": (
        "Implement associative key-value mapping from first principles using linear "
        "probing, tombstone deletion, and load-factor-triggered resizing."
    ),
    "explanation": (
        "Keys hash into a power-of-two slot table indexed via bitmask. Collisions "
        "advance linearly until locating the key, an empty slot, or a reusable tombstone. "
        "Table doubles whenever (size + tombstones) / capacity exceeds 0.65, keeping probe "
        "lengths short and cleaning accumulated tombstones during rehash."
    ),
    "time_complexity": "get/set/delete O(1) average, O(n) worst-case under adversarial collisions",
    "space_complexity": "O(n) with ~35%+ headroom below max load factor",
    "applications": [
        "Language runtime symbol dictionaries",
        "In-memory caches and deduplication sets",
        "Counting/grouping aggregations in ETL jobs",
    ],
    "limitations": [
        "Slower than CPython's C-implemented dict with compact insertion-ordered arrays.",
        "Heavy delete/insert churn relies on resize thresholds to purge tombstones.",
    ],
    "example_input": "put 250 keys, delete 80 keys, lookup remaining",
    "example_output": "size=170, max_load_factor<=0.65",
}

_EMPTY = object()
_TOMBSTONE = object()


class HashTable:
    """Linear-probing open-addressing hash map."""

    MAX_LOAD_FACTOR = 0.65

    def __init__(self, initial_capacity: int = 16) -> None:
        cap = 1
        while cap < max(8, initial_capacity):
            cap *= 2
        self._keys: list[Any] = [_EMPTY] * cap
        self._values: list[Any] = [None] * cap
        self._size = 0
        self._tombstones = 0
        self.total_probes = 0
        self.resize_count = 0

    @property
    def capacity(self) -> int:
        return len(self._keys)

    @property
    def load_factor(self) -> float:
        return (self._size + self._tombstones) / len(self._keys)

    def _find_slot(self, key: Any) -> tuple[int, bool]:
        mask = len(self._keys) - 1
        idx = hash(key) & mask
        first_tombstone = -1
        for _ in range(len(self._keys)):
            self.total_probes += 1
            slot_key = self._keys[idx]
            if slot_key is _EMPTY:
                return (first_tombstone if first_tombstone != -1 else idx), False
            if slot_key is _TOMBSTONE:
                if first_tombstone == -1:
                    first_tombstone = idx
            elif slot_key == key:
                return idx, True
            idx = (idx + 1) & mask
        raise RuntimeError("HashTable probe cycle exhausted")

    def _rehash(self, new_capacity: int) -> None:
        old_keys, old_values = self._keys, self._values
        self._keys = [_EMPTY] * new_capacity
        self._values = [None] * new_capacity
        self._size = 0
        self._tombstones = 0
        self.resize_count += 1
        for k, v in zip(old_keys, old_values, strict=False):
            if k is not _EMPTY and k is not _TOMBSTONE:
                self[k] = v

    def __setitem__(self, key: Any, value: Any) -> None:
        if (self._size + self._tombstones + 1) / len(self._keys) > self.MAX_LOAD_FACTOR:
            target = len(self._keys) * (2 if self._size / len(self._keys) > 0.35 else 1)
            self._rehash(target)
        idx, found = self._find_slot(key)
        if not found:
            if self._keys[idx] is _TOMBSTONE:
                self._tombstones -= 1
            self._size += 1
        self._keys[idx] = key
        self._values[idx] = value

    def __getitem__(self, key: Any) -> Any:
        idx, found = self._find_slot(key)
        if not found:
            raise KeyError(key)
        return self._values[idx]

    def get(self, key: Any, default: Any = None) -> Any:
        idx, found = self._find_slot(key)
        return self._values[idx] if found else default

    def __delitem__(self, key: Any) -> None:
        idx, found = self._find_slot(key)
        if not found:
            raise KeyError(key)
        self._keys[idx] = _TOMBSTONE
        self._values[idx] = None
        self._size -= 1
        self._tombstones += 1

    def __contains__(self, key: Any) -> bool:
        _, found = self._find_slot(key)
        return found

    def __len__(self) -> int:
        return self._size

    def __iter__(self) -> Iterator[Any]:
        for k in self._keys:
            if k is not _EMPTY and k is not _TOMBSTONE:
                yield k


def run_experiment() -> dict:
    table = HashTable(initial_capacity=16)
    inserted = 300
    for i in range(inserted):
        table[f"metric_{i}"] = i * 3
    for i in range(0, inserted, 3):
        del table[f"metric_{i}"]

    probes_before = table.total_probes
    hits = sum(1 for i in range(inserted) if (i % 3 != 0) and table.get(f"metric_{i}") == i * 3)
    lookup_probes = table.total_probes - probes_before

    return build_result(
        task_id="DS-006",
        title=EXPERIMENT_META["title"],
        parameters={"inserted": inserted, "deleted": 100, "max_load_factor": table.MAX_LOAD_FACTOR},
        metrics={
            "remaining_keys": len(table),
            "table_capacity": table.capacity,
            "resize_count": table.resize_count,
            "load_factor": round(table.load_factor, 3),
            "verified_hits": hits,
            "avg_lookup_probes": round(lookup_probes / hits, 2),
        },
        observations=[
            f"Average lookup probe length stayed at {lookup_probes / hits:.2f} under load factor {table.load_factor:.2f}.",
            "Tombstone slots preserved linear-probe chains after deleting one-third of entries.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
