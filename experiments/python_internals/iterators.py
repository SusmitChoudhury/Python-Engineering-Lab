"""Custom iterator protocol implementations: chunked, windowed, and lazy range."""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable, Iterator
from typing import Generic, TypeVar

from experiments._base import build_result, emit_json

T = TypeVar("T")

EXPERIMENT_META = {
    "id": "PI-002",
    "title": "Iterator Protocol & Sliding Windows",
    "category": "python_internals",
    "problem_statement": (
        "Build reusable lazy iterator classes implementing __iter__ and __next__ to "
        "process arbitrarily large streams in fixed batches or overlapping sliding windows."
    ),
    "explanation": (
        "Implementing the iterator protocol explicitly decouples iterable containers "
        "from cursor state. SlidingWindow maintains a bounded deque(maxlen=size) so "
        "each yielded window requires only O(window_size) memory regardless of stream length."
    ),
    "time_complexity": "O(n) single streaming pass",
    "space_complexity": "O(k) where k is batch or window size",
    "applications": [
        "Streaming moving averages and anomaly detection",
        "Batching database inserts or API payloads",
        "N-gram tokenization over large documents",
    ],
    "limitations": [
        "Single-pass iterators exhaust after traversal and cannot be randomly indexed.",
        "Returning tuple copies of windows trades tiny allocations for immutability safety.",
    ],
    "example_input": "SlidingWindow([1, 2, 3, 4, 5], size=3)",
    "example_output": "[(1, 2, 3), (2, 3, 4), (3, 4, 5)]",
}


class SlidingWindow(Generic[T]):
    """Iterator yielding overlapping fixed-size tuple windows."""

    def __init__(self, source: Iterable[T], size: int) -> None:
        if size <= 0:
            raise ValueError("window size must be positive")
        self._iterator: Iterator[T] = iter(source)
        self._size = size
        self._buffer: deque[T] = deque(maxlen=size)

    def __iter__(self) -> SlidingWindow[T]:
        return self

    def __next__(self) -> tuple[T, ...]:
        while len(self._buffer) < self._size:
            self._buffer.append(next(self._iterator))
            if len(self._buffer) == self._size:
                return tuple(self._buffer)
        self._buffer.append(next(self._iterator))
        return tuple(self._buffer)


class ChunkIterator(Generic[T]):
    """Iterator yielding non-overlapping batches up to batch_size items."""

    def __init__(self, source: Iterable[T], batch_size: int) -> None:
        if batch_size <= 0:
            raise ValueError("batch_size must be positive")
        self._iterator = iter(source)
        self._batch_size = batch_size

    def __iter__(self) -> ChunkIterator[T]:
        return self

    def __next__(self) -> list[T]:
        batch: list[T] = []
        for _ in range(self._batch_size):
            try:
                batch.append(next(self._iterator))
            except StopIteration:
                break
        if not batch:
            raise StopIteration
        return batch


class FloatRange:
    """Reusable iterable generating evenly spaced floating-point steps."""

    def __init__(self, start: float, stop: float, step: float = 1.0) -> None:
        if step == 0:
            raise ValueError("step must not be zero")
        self.start = start
        self.stop = stop
        self.step = step

    def __iter__(self) -> Iterator[float]:
        idx = 0
        while True:
            val = round(self.start + idx * self.step, 10)
            if (self.step > 0 and val >= self.stop) or (self.step < 0 and val <= self.stop):
                break
            yield val
            idx += 1


def run_experiment() -> dict:
    samples = [10, 12, 15, 13, 18, 22, 21, 25]
    windows = list(SlidingWindow(samples, size=3))
    moving_avgs = [round(sum(w) / len(w), 2) for w in windows]
    batches = list(ChunkIterator(range(10), batch_size=3))
    grid = list(FloatRange(0.0, 1.0, 0.25))

    return build_result(
        task_id="PI-002",
        title=EXPERIMENT_META["title"],
        parameters={"stream_length": len(samples), "window_size": 3, "batch_size": 3},
        metrics={
            "windows_emitted": len(windows),
            "moving_averages": moving_avgs,
            "batches_emitted": len(batches),
            "last_batch_size": len(batches[-1]),
            "float_grid": grid,
        },
        observations=[
            "FloatRange avoids cumulative rounding drift by computing start + idx * step.",
            "SlidingWindow emitted moving averages without materializing intermediate slices.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
