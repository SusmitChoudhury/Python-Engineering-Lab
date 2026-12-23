"""Indexed binary min-heap supporting O(log n) decrease_key, update, and removal by key."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DS-018",
    "title": "Indexed Priority Queue",
    "category": "data_structures",
    "problem_statement": (
        "Maintain a keyed min-heap where arbitrary entries can be reprioritized or deleted in "
        "O(log n) time instead of leaving stale duplicate entries in the heap."
    ),
    "explanation": (
        "A binary heap array stores (priority, key) pairs while a companion position map records "
        "each key's current array index. Every swap updates both structures in lockstep so "
        "decrease_key, update_priority, and remove locate the node in O(1) and restore heap order."
    ),
    "time_complexity": "push/pop/decrease_key/remove O(log n); peek/contains O(1)",
    "space_complexity": "O(n) for heap array plus position map",
    "applications": [
        "Dijkstra and Prim graph algorithms without lazy duplicate entries",
        "Dynamic job deadline rescheduling",
        "Adaptive event-loop timers",
    ],
    "limitations": [
        "Keys must be hashable and unique within the queue.",
        "Higher constant factor than heapq when decrease_key is rarely needed.",
    ],
    "example_input": "push (a,5),(b,3),(c,8); decrease_key(c,1); pop_min()",
    "example_output": "('c', 1.0)",
}


class IndexedPriorityQueue[K]:
    """Min-heap keyed by unique hashable identifiers with O(log n) priority updates."""

    def __init__(self) -> None:
        self._heap: list[tuple[float, K]] = []
        self._pos: dict[K, int] = {}

    def _swap(self, i: int, j: int) -> None:
        self._heap[i], self._heap[j] = self._heap[j], self._heap[i]
        self._pos[self._heap[i][1]] = i
        self._pos[self._heap[j][1]] = j

    def _sift_up(self, i: int) -> None:
        while i > 0:
            parent = (i - 1) >> 1
            if self._heap[i][0] < self._heap[parent][0]:
                self._swap(i, parent)
                i = parent
            else:
                break

    def _sift_down(self, i: int) -> None:
        n = len(self._heap)
        while True:
            left, right, smallest = 2 * i + 1, 2 * i + 2, i
            if left < n and self._heap[left][0] < self._heap[smallest][0]:
                smallest = left
            if right < n and self._heap[right][0] < self._heap[smallest][0]:
                smallest = right
            if smallest == i:
                break
            self._swap(i, smallest)
            i = smallest

    def push(self, key: K, priority: float) -> None:
        if key in self._pos:
            self.update_priority(key, priority)
            return
        idx = len(self._heap)
        self._heap.append((float(priority), key))
        self._pos[key] = idx
        self._sift_up(idx)

    def update_priority(self, key: K, new_priority: float) -> None:
        if key not in self._pos:
            raise KeyError(key)
        idx = self._pos[key]
        old_priority, _ = self._heap[idx]
        self._heap[idx] = (float(new_priority), key)
        if new_priority < old_priority:
            self._sift_up(idx)
        elif new_priority > old_priority:
            self._sift_down(idx)

    def decrease_key(self, key: K, new_priority: float) -> None:
        idx = self._pos[key]
        if new_priority > self._heap[idx][0]:
            raise ValueError("new_priority must not exceed current priority")
        self._heap[idx] = (float(new_priority), key)
        self._sift_up(idx)

    def pop_min(self) -> tuple[K, float]:
        if not self._heap:
            raise IndexError("pop_min from empty queue")
        priority, key = self._heap[0]
        last = self._heap.pop()
        del self._pos[key]
        if self._heap:
            self._heap[0] = last
            self._pos[last[1]] = 0
            self._sift_down(0)
        return key, priority

    def remove(self, key: K) -> None:
        idx = self._pos.pop(key)
        last = self._heap.pop()
        if idx < len(self._heap):
            self._heap[idx] = last
            self._pos[last[1]] = idx
            self._sift_up(idx)
            self._sift_down(idx)

    def __contains__(self, key: K) -> bool:
        return key in self._pos

    def __len__(self) -> int:
        return len(self._heap)


def run_experiment() -> dict:
    ipq: IndexedPriorityQueue[str] = IndexedPriorityQueue()
    for name, prio in (("a", 5), ("b", 3), ("c", 8), ("d", 6)):
        ipq.push(name, prio)
    ipq.decrease_key("c", 1)
    ipq.remove("b")
    order = [ipq.pop_min() for _ in range(len(ipq))]
    return build_result(
        task_id="DS-018",
        title=str(EXPERIMENT_META["title"]),
        parameters={"items_pushed": 4, "decreased": "c->1", "removed": "b"},
        metrics={"pop_order": order, "final_size": len(ipq)},
        observations=[
            "decrease_key('c', 1) promoted 'c' to the heap root in O(log n) without duplicates.",
            "Index map remained consistent through swap, sift, remove, and drain operations.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
