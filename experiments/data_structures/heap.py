"""Binary MinHeap with bottom-up Floyd heapify and top-k selection."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Generic, TypeVar

from experiments._base import build_result, emit_json

T = TypeVar("T")

EXPERIMENT_META = {
    "id": "DS-005",
    "title": "Binary Min-Heap & Top-K Selection",
    "category": "data_structures",
    "problem_statement": (
        "Maintain dynamic priority access with O(1) minimum inspection, O(log n) updates, "
        "and O(n) linear-time heap construction using Floyd's sift-down algorithm."
    ),
    "explanation": (
        "Stores a complete binary tree implicitly in a contiguous Python list where "
        "children of i live at 2i+1 and 2i+2. Bottom-up heapify starts from n//2 - 1 "
        "and sifts down, achieving O(n) total comparisons instead of O(n log n)."
    ),
    "time_complexity": "heapify O(n), push O(log n), pop O(log n), peek O(1)",
    "space_complexity": "O(n) contiguous storage",
    "applications": [
        "Dijkstra shortest-path priority queues",
        "Event-driven simulation clocks",
        "Streaming top-k ranking pipelines",
    ],
    "limitations": [
        "Arbitrary decrease-key requires an external index map (not included here).",
        "Unstable ordering among equal priorities unless wrapped in (priority, seq, item).",
    ],
    "example_input": "heapify([9, 4, 7, 1, 8, 3, 2]); top_k_largest(values, 3)",
    "example_output": "min=1, top_3=[9, 8, 7]",
}


class MinHeap(Generic[T]):
    """Array-backed binary min-heap built without relying on heapq."""

    def __init__(self, items: Iterable[T] = ()) -> None:
        self._data: list[T] = list(items)
        if len(self._data) > 1:
            for idx in range(len(self._data) // 2 - 1, -1, -1):
                self._sift_down(idx)

    def push(self, value: T) -> None:
        self._data.append(value)
        self._sift_up(len(self._data) - 1)

    def pop(self) -> T:
        if not self._data:
            raise IndexError("pop from empty MinHeap")
        root = self._data[0]
        last = self._data.pop()
        if self._data:
            self._data[0] = last
            self._sift_down(0)
        return root

    def peek(self) -> T:
        if not self._data:
            raise IndexError("peek from empty MinHeap")
        return self._data[0]

    def _sift_up(self, idx: int) -> None:
        data = self._data
        while idx > 0:
            parent = (idx - 1) // 2
            if data[idx] < data[parent]:  # type: ignore[operator]
                data[idx], data[parent] = data[parent], data[idx]
                idx = parent
            else:
                break

    def _sift_down(self, idx: int) -> None:
        data = self._data
        n = len(data)
        while True:
            left = 2 * idx + 1
            right = left + 1
            smallest = idx
            if left < n and data[left] < data[smallest]:  # type: ignore[operator]
                smallest = left
            if right < n and data[right] < data[smallest]:  # type: ignore[operator]
                smallest = right
            if smallest == idx:
                break
            data[idx], data[smallest] = data[smallest], data[idx]
            idx = smallest

    def is_valid_heap(self) -> bool:
        n = len(self._data)
        for i in range(n // 2):
            left, right = 2 * i + 1, 2 * i + 2
            if left < n and self._data[i] > self._data[left]:  # type: ignore[operator]
                return False
            if right < n and self._data[i] > self._data[right]:  # type: ignore[operator]
                return False
        return True

    def __len__(self) -> int:
        return len(self._data)


def top_k_largest(values: Iterable[T], k: int) -> list[T]:
    """Select k largest items in O(n log k) time using a bounded MinHeap."""
    if k <= 0:
        return []
    heap: MinHeap[T] = MinHeap()
    for val in values:
        if len(heap) < k:
            heap.push(val)
        elif val > heap.peek():  # type: ignore[operator]
            heap.pop()
            heap.push(val)
    out = [heap.pop() for _ in range(len(heap))]
    out.reverse()
    return out


def run_experiment() -> dict:
    data = [42, 7, 19, 88, 3, 55, 12, 91, 27, 64, 15, 73]
    heap = MinHeap(data)
    valid = heap.is_valid_heap()
    sorted_out = [heap.pop() for _ in range(len(heap))]
    top3 = top_k_largest(data, 3)

    return build_result(
        task_id="DS-005",
        title=EXPERIMENT_META["title"],
        parameters={"input_size": len(data), "k": 3},
        metrics={
            "heap_invariant_valid": valid,
            "sorted_matches_builtin": sorted_out == sorted(data),
            "min_element": sorted_out[0],
            "top_3_largest": top3,
        },
        observations=[
            "Bottom-up heapify produced a valid min-heap invariant across all internal nodes.",
            "Bounded MinHeap retained only k=3 elements while scanning the entire input stream.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
