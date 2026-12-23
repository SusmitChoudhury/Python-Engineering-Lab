"""O(1) Least Frequently Used (LFU) cache with LRU tie-breaking per frequency bucket."""

from __future__ import annotations

from collections import OrderedDict

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DS-014",
    "title": "O(1) LFU Cache",
    "category": "data_structures",
    "problem_statement": (
        "Evict the least frequently accessed key on cache overflow, breaking frequency ties by "
        "least recent use, all in O(1) time."
    ),
    "explanation": (
        "Keys are mapped to (value, frequency) entries and grouped into per-frequency "
        "OrderedDict buckets that preserve recency order. Tracking min_freq locates the victim "
        "bucket immediately; promoting a key deletes it from bucket f, inserts into f + 1, and "
        "increments min_freq if bucket f becomes empty."
    ),
    "time_complexity": "get O(1) amortized, put O(1) amortized",
    "space_complexity": "O(capacity)",
    "applications": [
        "CDN edge caches favoring repeatedly popular assets",
        "Scan-resistant database buffer pool policies",
        "Hot-key throttling and feature store caching",
    ],
    "limitations": [
        "Frequency counts do not decay automatically, so stale hot keys can linger.",
        "Higher constant factor and dict overhead than a pure LRU cache.",
    ],
    "example_input": "capacity=2; put(1,1),(2,2); get(1); put(3,3)",
    "example_output": "evicted=2 (freq=1), retained=[1, 3]",
}


class LFUCache[K, V]:
    """O(1) LFU cache breaking frequency ties via LRU order."""

    def __init__(self, capacity: int) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self._entries: dict[K, tuple[V, int]] = {}
        self._buckets: dict[int, OrderedDict[K, None]] = {}
        self._min_freq = 0
        self.evictions = 0

    def _promote(self, key: K, value: V, freq: int) -> None:
        bucket = self._buckets[freq]
        del bucket[key]
        if not bucket:
            del self._buckets[freq]
            if self._min_freq == freq:
                self._min_freq = freq + 1
        new_freq = freq + 1
        self._entries[key] = (value, new_freq)
        target = self._buckets.setdefault(new_freq, OrderedDict())
        target[key] = None

    def get(self, key: K) -> V | None:
        entry = self._entries.get(key)
        if entry is None:
            return None
        value, freq = entry
        self._promote(key, value, freq)
        return value

    def put(self, key: K, value: V) -> None:
        entry = self._entries.get(key)
        if entry is not None:
            _, freq = entry
            self._promote(key, value, freq)
            return
        if len(self._entries) >= self.capacity:
            victim_bucket = self._buckets[self._min_freq]
            victim_key, _ = victim_bucket.popitem(last=False)
            del self._entries[victim_key]
            if not victim_bucket:
                del self._buckets[self._min_freq]
            self.evictions += 1
        self._entries[key] = (value, 1)
        self._buckets.setdefault(1, OrderedDict())[key] = None
        self._min_freq = 1

    def frequency_of(self, key: K) -> int:
        entry = self._entries.get(key)
        return 0 if entry is None else entry[1]

    def __len__(self) -> int:
        return len(self._entries)


def run_experiment() -> dict:
    cache: LFUCache[int, int] = LFUCache(capacity=2)
    cache.put(1, 10)
    cache.put(2, 20)
    _ = cache.get(1)
    cache.put(3, 30)
    hit_1 = cache.get(1)
    miss_2 = cache.get(2)
    cache.put(4, 40)
    return build_result(
        task_id="DS-014",
        title=str(EXPERIMENT_META["title"]),
        parameters={"capacity": cache.capacity},
        metrics={
            "hit_key_1": hit_1,
            "miss_key_2": miss_2 is None,
            "evictions": cache.evictions,
            "retained_size": len(cache),
            "freq_of_1": cache.frequency_of(1),
        },
        observations=[
            "Key 2 was evicted because key 1 had frequency 2 while key 2 remained at 1.",
            "Inserting key 4 evicted key 3 (freq 1) while preserving frequently read key 1.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
