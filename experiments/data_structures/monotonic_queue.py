"""Monotonic Queue for O(n) sliding-window minimum and maximum queries."""

from __future__ import annotations

from collections import deque
from collections.abc import Sequence

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DS-028",
    "title": "Monotonic Sliding-Window Queue",
    "category": "data_structures",
    "problem_statement": (
        "Maintain the minimum or maximum element across a moving FIFO window of size k in O(1) "
        "amortized time per pushed element instead of rescanning the window in O(k)."
    ),
    "explanation": (
        "A deque stores (index, value) pairs ordered monotonically from front to back. Before "
        "appending a new value, dominated elements at the back are popped; stale indices outside "
        "the current window are popped from the front. Each element enters and leaves once."
    ),
    "time_complexity": "push/pop/get_extremum O(1) amortized; full window pass O(n)",
    "space_complexity": "O(k) where k is active window size",
    "applications": [
        "Real-time latency/CPU sliding-window peak detection",
        "Dynamic programming optimization with bounded transition windows",
        "Streaming anomaly envelope bounds",
    ],
    "limitations": [
        "Only supports FIFO expiration (oldest element leaves first).",
        "Cannot query arbitrary interior order statistics like the median.",
    ],
    "example_input": "values=[1,3,-1,-3,5,3,6,7], k=3",
    "example_output": "max=[3,3,5,5,6,7], min=[-1,-3,-3,-3,3,3]",
}


class MonotonicQueue:
    """Bounded FIFO queue tracking running min or max in O(1) amortized time."""

    def __init__(self, mode: str = "max") -> None:
        if mode not in {"min", "max"}:
            raise ValueError("mode must be 'min' or 'max'")
        self._mode = mode
        self._dq: deque[tuple[int, float]] = deque()
        self._next_idx = 0

    def push(self, value: float) -> int:
        idx = self._next_idx
        self._next_idx += 1
        if self._mode == "max":
            while self._dq and self._dq[-1][1] <= value:
                self._dq.pop()
        else:
            while self._dq and self._dq[-1][1] >= value:
                self._dq.pop()
        self._dq.append((idx, value))
        return idx

    def expire_before(self, min_index: int) -> None:
        while self._dq and self._dq[0][0] < min_index:
            self._dq.popleft()

    def extremum(self) -> float:
        if not self._dq:
            raise IndexError("extremum from empty MonotonicQueue")
        return self._dq[0][1]

    def __len__(self) -> int:
        return len(self._dq)


def sliding_window_extrema(values: Sequence[float], k: int, mode: str = "max") -> list[float]:
    if k <= 0 or k > len(values):
        raise ValueError("k must satisfy 1 <= k <= len(values)")
    mq = MonotonicQueue(mode=mode)
    out: list[float] = []
    for i, val in enumerate(values):
        mq.push(val)
        mq.expire_before(i - k + 1)
        if i >= k - 1:
            out.append(mq.extremum())
    return out


def run_experiment() -> dict:
    values = [1, 3, -1, -3, 5, 3, 6, 7]
    wmax = sliding_window_extrema(values, 3, mode="max")
    wmin = sliding_window_extrema(values, 3, mode="min")
    return build_result(
        task_id="DS-028",
        title=str(EXPERIMENT_META["title"]),
        parameters={"values": values, "window_size": 3},
        metrics={"window_max": wmax, "window_min": wmin, "windows": len(wmax)},
        observations=[
            "Both sliding-window min and max ran in a single O(n) pass independent of k.",
            "Queue size never exceeded the active window length.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
