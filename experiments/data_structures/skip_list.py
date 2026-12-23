"""Probabilistic Skip List providing expected O(log n) ordered map operations."""

from __future__ import annotations

import random

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DS-015",
    "title": "Probabilistic Skip List",
    "category": "data_structures",
    "problem_statement": (
        "Maintain sorted keys with fast lookup, insertion, deletion, and range scans without "
        "complex tree rotation rebalancing."
    ),
    "explanation": (
        "A skip list layers linked lists so higher levels skip exponentially more nodes. Each "
        "inserted key flips a biased coin (p=0.5) to pick its tower height. Search descends "
        "from the top level, stepping forward while keys remain strictly smaller."
    ),
    "time_complexity": "search/insert/delete O(log n) expected, O(n) worst case",
    "space_complexity": "O(n) expected pointers (average 2 pointers per node at p=0.5)",
    "applications": [
        "LSM-tree in-memory write buffers (memtables)",
        "Sorted sets in key-value stores (e.g., Redis zset)",
        "Lock-free concurrent ordered maps",
    ],
    "limitations": [
        "Probabilistic balancing provides expected rather than strict worst-case O(log n).",
        "Linked nodes exhibit poorer cache locality than B-trees or sorted arrays.",
    ],
    "example_input": "insert [10, 3, 7, 15, 1, 12]; delete 7; range(3, 12)",
    "example_output": "[3, 10, 12]",
}


class _SkipNode:
    __slots__ = ("forward", "key")

    def __init__(self, key: int, level: int) -> None:
        self.key = key
        self.forward: list[_SkipNode | None] = [None] * level


class SkipList:
    """Ordered integer set backed by a seeded probabilistic skip list."""

    def __init__(self, max_level: int = 16, p: float = 0.5, seed: int = 42) -> None:
        self._max_level = max_level
        self._p = p
        self._rng = random.Random(seed)
        self._header = _SkipNode(0, max_level)
        self._level = 1
        self._size = 0

    def _random_level(self) -> int:
        lvl = 1
        while lvl < self._max_level and self._rng.random() < self._p:
            lvl += 1
        return lvl

    def _find_preds(self, key: int) -> list[_SkipNode]:
        preds = [self._header] * self._max_level
        curr = self._header
        for i in range(self._level - 1, -1, -1):
            nxt = curr.forward[i]
            while nxt is not None and nxt.key < key:
                curr = nxt
                nxt = curr.forward[i]
            preds[i] = curr
        return preds

    def insert(self, key: int) -> None:
        preds = self._find_preds(key)
        cand = preds[0].forward[0]
        if cand is not None and cand.key == key:
            return
        lvl = self._random_level()
        if lvl > self._level:
            self._level = lvl
        node = _SkipNode(key, lvl)
        for i in range(lvl):
            node.forward[i] = preds[i].forward[i]
            preds[i].forward[i] = node
        self._size += 1

    def contains(self, key: int) -> bool:
        curr = self._header
        for i in range(self._level - 1, -1, -1):
            nxt = curr.forward[i]
            while nxt is not None and nxt.key < key:
                curr = nxt
                nxt = curr.forward[i]
        cand = curr.forward[0]
        return cand is not None and cand.key == key

    def delete(self, key: int) -> bool:
        preds = self._find_preds(key)
        target = preds[0].forward[0]
        if target is None or target.key != key:
            return False
        for i in range(self._level):
            if preds[i].forward[i] is not target:
                break
            preds[i].forward[i] = target.forward[i]
        while self._level > 1 and self._header.forward[self._level - 1] is None:
            self._level -= 1
        self._size -= 1
        return True

    def range_query(self, lo: int, hi: int) -> list[int]:
        preds = self._find_preds(lo)
        curr = preds[0].forward[0]
        out: list[int] = []
        while curr is not None and curr.key <= hi:
            out.append(curr.key)
            curr = curr.forward[0]
        return out

    @property
    def height(self) -> int:
        return self._level

    def __len__(self) -> int:
        return self._size


def run_experiment() -> dict:
    sl = SkipList(seed=7)
    rng = random.Random(19)
    keys = rng.sample(range(500), 120)
    for k in keys:
        sl.insert(k)
    removed = sum(1 for k in keys[:20] if sl.delete(k))
    sub = sl.range_query(100, 150)
    return build_result(
        task_id="DS-015",
        title=str(EXPERIMENT_META["title"]),
        parameters={"inserted": len(keys), "deleted": removed},
        metrics={
            "current_size": len(sl),
            "tower_height": sl.height,
            "range_100_150_count": len(sub),
            "range_sorted": sub == sorted(sub),
        },
        observations=[
            "Multi-level forward pointers kept search height logarithmic without tree rotations.",
            "Range query traversed bottom-level links sequentially after a single predecessor lookup.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
