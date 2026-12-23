"""Discrete-event task scheduler simulator backed by a min-heap."""

from __future__ import annotations

import heapq
from collections.abc import Callable
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-014",
    "title": "Discrete-Event Loop Simulator",
    "category": "systems_networking",
    "problem_statement": (
        "Execute timed callbacks in strict chronological order using a deterministic "
        "priority-queue event loop supporting nested scheduling and cancellation."
    ),
    "explanation": (
        "Scheduled tasks are stored as (run_at, seq, name) tuples in a binary min-heap so "
        "ties break in FIFO insertion order. Cancelling removes a task id from the active "
        "set for lazy deletion in O(1), advancing virtual clock time directly to the next event."
    ),
    "time_complexity": "O(log n) schedule; O(1) cancel; O(n log n) full drain",
    "space_complexity": "O(n) queued events",
    "applications": [
        "Network protocol discrete-event simulators",
        "Async runtime timer wheels and call_later queues",
        "Deterministic game/physics simulation replay",
    ],
    "limitations": [
        "Virtual-time single-threaded loop without real I/O readiness polling.",
        "Lazy cancellation retains cancelled heap entries until popped.",
    ],
    "example_input": "schedule('tick', 1.0), schedule('fast', 0.2), cancel('drop')",
    "example_output": "executed=['fast@0.2', 'tick@1.0', ...]",
}


class EventLoopSim:
    """Min-heap virtual-time event loop supporting lazy task cancellation."""

    def __init__(self) -> None:
        self.now = 0.0
        self._seq = 0
        self._heap: list[tuple[float, int, str, Callable[[EventLoopSim], None]]] = []
        self._active: set[int] = set()
        self.log: list[tuple[float, str]] = []

    def schedule(self, delay: float, name: str, callback: Callable[[EventLoopSim], None] | None = None) -> int:
        if delay < 0:
            raise ValueError("delay must be non-negative")
        task_id = self._seq
        self._seq += 1
        fn = callback if callback is not None else (lambda _loop: None)
        heapq.heappush(self._heap, (self.now + delay, task_id, name, fn))
        self._active.add(task_id)
        return task_id

    def cancel(self, task_id: int) -> bool:
        if task_id in self._active:
            self._active.remove(task_id)
            return True
        return False

    def run(self, *, max_time: float | None = None) -> list[tuple[float, str]]:
        while self._heap:
            run_at, task_id, name, fn = self._heap[0]
            if max_time is not None and run_at > max_time:
                break
            heapq.heappop(self._heap)
            if task_id not in self._active:
                continue
            self._active.remove(task_id)
            self.now = run_at
            self.log.append((round(run_at, 6), name))
            fn(self)
        return list(self.log)


def run_experiment() -> dict[str, Any]:
    loop = EventLoopSim()
    loop.schedule(5.0, "flush_metrics")
    dropped = loop.schedule(2.0, "cancelled_retry")
    loop.schedule(1.0, "handshake", lambda ev: ev.schedule(1.5, "data_frame"))
    loop.schedule(1.0, "heartbeat")
    loop.cancel(dropped)
    executed = loop.run()
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"initial_events": 4, "cancelled_count": 1},
        metrics={
            "executed_events": [{"time": t, "name": n} for t, n in executed],
            "event_count": len(executed),
            "final_virtual_time": loop.now,
        },
        observations=[
            "Same-timestamp events ('handshake', 'heartbeat') executed in FIFO order.",
            "The cancelled task was skipped lazily while nested 'data_frame' ran at t=2.5.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
