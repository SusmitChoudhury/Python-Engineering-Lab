"""Lazy iterator composition with chain, islice, groupby, batched, and pairwise."""

from __future__ import annotations

from collections.abc import Iterable
from itertools import batched, chain, groupby, islice, pairwise

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-016",
    "title": "Itertools Lazy Combinators",
    "category": "python_internals",
    "problem_statement": (
        "Perform stream flattening, prefix slicing, run-length grouping, fixed-size "
        "batching, and adjacent-difference checks without materializing full copies."
    ),
    "explanation": (
        "C-implemented itertools combinators operate lazily one element at a time. "
        "Using chain, islice, groupby, batched (Python 3.12+), and pairwise keeps "
        "peak memory proportional to the current batch or group rather than stream length."
    ),
    "time_complexity": "O(N) single pass per combinator",
    "space_complexity": "O(B) for batch size B; O(1) for chain/islice/pairwise",
    "applications": [
        "Chunked API uploads and database bulk inserts",
        "Log run-length compression and streak detection",
        "Adjacent delta checks over sorted telemetry series",
    ],
    "limitations": [
        "groupby only merges consecutive equal keys; sort first if global grouping is needed.",
        "Iterators are single-use and exhaust once consumed.",
    ],
    "example_input": "streams=[[1, 2], [2, 3, 5, 8]], batch_size=2",
    "example_output": "batches=[(1, 2), (2, 3), (5, 8)], deltas=[1, 0, 1, 2, 3]",
}


def run_length_encode[T](items: Iterable[T]) -> list[tuple[T, int]]:
    """Compress consecutive identical values using itertools.groupby."""
    return [(key, sum(1 for _ in group)) for key, group in groupby(items)]


def batch_stream[T](streams: Iterable[Iterable[T]], size: int) -> list[tuple[T, ...]]:
    """Flatten multiple iterables and emit fixed-size tuples using chain and batched."""
    if size <= 0:
        raise ValueError("size must be positive")
    return list(batched(chain.from_iterable(streams), size, strict=False))


def adjacent_deltas(values: Iterable[float]) -> list[float]:
    """Compute consecutive differences using itertools.pairwise."""
    return [curr - prev for prev, curr in pairwise(values)]


def take_window[T](items: Iterable[T], start: int, stop: int) -> list[T]:
    """Slice an arbitrary iterable lazily with itertools.islice."""
    return list(islice(items, start, stop))


def run_experiment() -> dict:
    streams = [[10, 10, 12], [15, 15, 15, 21]]
    flat_head = take_window(chain.from_iterable(streams), 0, 5)
    batches = batch_stream(streams, 3)
    rle = run_length_encode(chain.from_iterable(streams))
    deltas = adjacent_deltas(chain.from_iterable(streams))
    return build_result(
        task_id="PI-016",
        title=str(EXPERIMENT_META["title"]),
        parameters={"stream_count": len(streams), "batch_size": 3},
        metrics={
            "flat_head": flat_head,
            "batches": [list(b) for b in batches],
            "rle": [[k, c] for k, c in rle],
            "deltas": deltas,
            "monotonic_non_decreasing": all(d >= 0 for d in deltas),
        },
        observations=[
            "chain + batched produced fixed-size chunks with the trailing partial batch preserved.",
            "pairwise verified stream monotonicity in a single O(1)-memory pass.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
