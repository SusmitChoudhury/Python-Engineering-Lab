"""O(1) Least Recently Used (LRU) cache backed by a hash map and doubly linked list."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DS-013",
    "title": "O(1) LRU Cache",
    "category": "data_structures",
    "problem_statement": (
        "Serve bounded-memory key lookups while evicting the entry unused for the longest time "
        "in strict O(1) time per get and put."
    ),
    "explanation": (
        "A dictionary maps keys directly to nodes inside a sentinel-bounded doubly linked list "
        "ordered from most-recently used (head) to least-recently used (tail). Accesses splice "
        "the node to the head; overflow unlinks the tail node and deletes its key."
    ),
    "time_complexity": "get O(1), put O(1), eviction O(1)",
    "space_complexity": "O(capacity)",
    "applications": [
        "Page-frame replacement buffers and database caches",
        "HTTP/API response memoization with fixed memory budgets",
        "DNS resolver hot-entry tables",
    ],
    "limitations": [
        "Sequential scans larger than capacity can flush hot working-set entries.",
        "Tracks recency only, not long-term access frequency.",
    ],
    "example_input": "capacity=3; put a=1,b=2,c=3; get a; put d=4",
    "example_output": "evicted='b', order=['d', 'a', 'c']",
}


class _Node[K, V]:
    __slots__ = ("key", "next", "prev", "value")

    def __init__(self, key: K, value: V) -> None:
        self.key = key
        self.value = value
        self.prev: _Node[K, V] | None = None
        self.next: _Node[K, V] | None = None


class LRUCache[K, V]:
    """Fixed-capacity LRU cache with hit/miss/eviction counters."""

    def __init__(self, capacity: int) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self._map: dict[K, _Node[K, V]] = {}
        self._head: _Node[K, V] = _Node(None, None)  # type: ignore[arg-type]
        self._tail: _Node[K, V] = _Node(None, None)  # type: ignore[arg-type]
        self._head.next = self._tail
        self._tail.prev = self._head
        self.hits = 0
        self.misses = 0
        self.evictions = 0

    def _unlink(self, node: _Node[K, V]) -> None:
        assert node.prev is not None and node.next is not None
        node.prev.next = node.next
        node.next.prev = node.prev

    def _insert_front(self, node: _Node[K, V]) -> None:
        first = self._head.next
        assert first is not None
        node.prev = self._head
        node.next = first
        self._head.next = node
        first.prev = node

    def get(self, key: K) -> V | None:
        node = self._map.get(key)
        if node is None:
            self.misses += 1
            return None
        self.hits += 1
        self._unlink(node)
        self._insert_front(node)
        return node.value

    def put(self, key: K, value: V) -> None:
        existing = self._map.get(key)
        if existing is not None:
            existing.value = value
            self._unlink(existing)
            self._insert_front(existing)
            return
        if len(self._map) >= self.capacity:
            lru = self._tail.prev
            assert lru is not None and lru is not self._head
            self._unlink(lru)
            del self._map[lru.key]
            self.evictions += 1
        node = _Node(key, value)
        self._map[key] = node
        self._insert_front(node)

    def keys_mru(self) -> list[K]:
        keys: list[K] = []
        curr = self._head.next
        while curr is not None and curr is not self._tail:
            keys.append(curr.key)
            curr = curr.next
        return keys

    def __len__(self) -> int:
        return len(self._map)


def run_experiment() -> dict:
    cache: LRUCache[str, int] = LRUCache(capacity=3)
    for k, v in (("a", 1), ("b", 2), ("c", 3)):
        cache.put(k, v)
    _ = cache.get("a")
    cache.put("d", 4)
    _ = cache.get("b")
    _ = cache.get("a")
    return build_result(
        task_id="DS-013",
        title=str(EXPERIMENT_META["title"]),
        parameters={"capacity": cache.capacity},
        metrics={
            "hits": cache.hits,
            "misses": cache.misses,
            "evictions": cache.evictions,
            "keys_mru": cache.keys_mru(),
        },
        observations=[
            "Reading 'a' promoted it to MRU so inserting 'd' evicted 'b' instead.",
            "Sentinel head/tail nodes eliminated edge-case branches during unlinking.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
