"""Ring-buffer circular queue and FIFO task scheduler comparison."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Generic, TypeVar

from experiments._base import build_result, emit_json

T = TypeVar("T")

EXPERIMENT_META = {
    "id": "DS-002",
    "title": "Circular Ring-Buffer Queue",
    "category": "data_structures",
    "problem_statement": (
        "Avoid O(n) front-shift penalties of Python list.pop(0) by implementing a "
        "fixed-capacity circular ring buffer with optional automatic growth."
    ),
    "explanation": (
        "Head and tail indices wrap modulo buffer capacity. When full and auto_grow is "
        "enabled, the backing array doubles and linearizes starting from head, yielding "
        "amortized O(1) enqueue and strict O(1) dequeue."
    ),
    "time_complexity": "enqueue O(1) amortized, dequeue O(1), peek O(1)",
    "space_complexity": "O(capacity)",
    "applications": [
        "Producer-consumer work buffers",
        "Sliding-window telemetry queues",
        "Breadth-first traversal frontiers",
    ],
    "limitations": [
        "Backing storage does not automatically shrink after large spikes.",
        "Single-threaded design; use queue.Queue for cross-thread synchronization.",
    ],
    "example_input": "capacity=4, auto_grow=True, enqueue 6 items, dequeue 3",
    "example_output": "capacity_after=8, remaining=3, front=3",
}


class CircularQueue(Generic[T]):
    """FIFO queue backed by a circular array with optional resizing."""

    def __init__(self, capacity: int = 8, auto_grow: bool = True) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self._buf: list[T | None] = [None] * capacity
        self._head = 0
        self._size = 0
        self._auto_grow = auto_grow

    @property
    def capacity(self) -> int:
        return len(self._buf)

    def enqueue(self, item: T) -> None:
        if self._size == len(self._buf):
            if not self._auto_grow:
                raise OverflowError("CircularQueue is full")
            self._resize(len(self._buf) * 2)
        tail = (self._head + self._size) % len(self._buf)
        self._buf[tail] = item
        self._size += 1

    def dequeue(self) -> T:
        if self._size == 0:
            raise IndexError("dequeue from empty CircularQueue")
        item = self._buf[self._head]
        self._buf[self._head] = None  # release reference for GC
        self._head = (self._head + 1) % len(self._buf)
        self._size -= 1
        return item  # type: ignore[return-value]

    def peek(self) -> T:
        if self._size == 0:
            raise IndexError("peek from empty CircularQueue")
        return self._buf[self._head]  # type: ignore[return-value]

    def extend(self, items: Iterable[T]) -> None:
        for item in items:
            self.enqueue(item)

    def _resize(self, new_capacity: int) -> None:
        new_buf: list[T | None] = [None] * new_capacity
        for i in range(self._size):
            new_buf[i] = self._buf[(self._head + i) % len(self._buf)]
        self._buf = new_buf
        self._head = 0

    def __len__(self) -> int:
        return self._size

    def __bool__(self) -> bool:
        return self._size > 0


def run_experiment() -> dict:
    q: CircularQueue[int] = CircularQueue(capacity=4, auto_grow=True)
    q.extend(range(100))
    drained = [q.dequeue() for _ in range(60)]
    q.extend(range(100, 140))
    return build_result(
        task_id="DS-002",
        title=EXPERIMENT_META["title"],
        parameters={"initial_capacity": 4, "enqueued_total": 140, "dequeued": 60},
        metrics={
            "final_size": len(q),
            "final_capacity": q.capacity,
            "first_dequeued": drained[0],
            "last_dequeued": drained[-1],
            "current_front": q.peek(),
        },
        observations=[
            "Clearing dequeued slots to None prevents loitering object references.",
            f"Buffer grew geometrically from 4 to {q.capacity} to preserve FIFO order across wrap-around.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
