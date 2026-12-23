"""Unit tests for all Python Internals experiments (PI-001 through PI-008)."""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest
from experiments.python_internals.asyncio_lab import run_bounded_batch
from experiments.python_internals.context_managers import AtomicFileWriter, measure_block
from experiments.python_internals.decorators import retry, timed, ttl_lru_cache
from experiments.python_internals.generators import (
    pipeline_filter_square,
    take,
    welford_accumulator,
)
from experiments.python_internals.iterators import ChunkIterator, FloatRange, SlidingWindow
from experiments.python_internals.memory_management import (
    RegularRecord,
    SlottedRecord,
    demonstrate_weakref_and_cycle,
    measure_allocation_bytes,
)
from experiments.python_internals.multiprocessing_lab import count_primes_in_range, split_ranges
from experiments.python_internals.multithreading import run_io_batch, verify_locked_counter


def test_decorator_retry_cache_and_timing() -> None:
    calls = {"n": 0}
    timings: list[float] = []

    @timed(timings)
    @retry(max_attempts=3, exceptions=(ValueError,))
    def flaky() -> str:
        calls["n"] += 1
        if calls["n"] < 3:
            raise ValueError("fail")
        return "done"

    assert flaky() == "done"
    assert flaky.__name__ == "flaky"
    assert calls["n"] == 3
    assert len(timings) == 1

    @ttl_lru_cache(maxsize=2, ttl_seconds=10.0)
    def double(x: int) -> int:
        return x * 2

    assert double(2) == 4
    assert double(2) == 4
    assert double(3) == 6
    assert double(4) == 8  # evicts 2
    assert double.cache_stats["hits"] == 1  # type: ignore[attr-defined]
    assert double.cache_stats["evictions"] == 1  # type: ignore[attr-defined]


def test_iterator_window_chunk_and_float_range() -> None:
    assert list(SlidingWindow([1, 2, 3, 4, 5], 3)) == [(1, 2, 3), (2, 3, 4), (3, 4, 5)]
    assert list(ChunkIterator(range(7), 3)) == [[0, 1, 2], [3, 4, 5], [6]]
    assert list(FloatRange(0.0, 1.0, 0.25)) == [0.0, 0.25, 0.5, 0.75]


def test_generator_pipeline_and_welford_coroutine() -> None:
    assert take(4, pipeline_filter_square(range(20), divisor=3)) == [0, 9, 36, 81]
    acc = welford_accumulator()
    next(acc)
    stats = {}
    for x in [2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0]:
        stats = acc.send(x)
    assert stats["count"] == 8.0
    assert stats["mean"] == pytest.approx(5.0)
    assert stats["variance"] == pytest.approx(4.571428, rel=1e-4)


def test_context_atomic_writer_rollback_and_timing(tmp_path: Path) -> None:
    target = tmp_path / "cfg.txt"
    timings: dict[str, float] = {}
    with measure_block("write", timings), AtomicFileWriter(target) as fh:
        fh.write("initial")
    assert target.read_text(encoding="utf-8") == "initial"
    assert timings["write"] >= 0.0

    with pytest.raises(RuntimeError), AtomicFileWriter(target) as fh:
        fh.write("partial-corrupt")
        raise RuntimeError("boom")
    assert target.read_text(encoding="utf-8") == "initial"
    assert not list(tmp_path.glob("*.tmp"))


def test_memory_slots_reduce_heap_and_gc_clears_cycles() -> None:
    reg_bytes = measure_allocation_bytes(RegularRecord, 5000)
    slot_bytes = measure_allocation_bytes(SlottedRecord, 5000)
    assert slot_bytes < reg_bytes
    weak_cleared, collected = demonstrate_weakref_and_cycle()
    assert weak_cleared is True
    assert collected >= 0


def test_multithreading_safe_counter_and_io_overlap() -> None:
    assert verify_locked_counter(threads=6, increments_each=300) == 1800
    seq_ms, conc_ms, results = run_io_batch(task_count=8, latency_s=0.015, workers=4)
    assert len(results) == 8
    assert conc_ms < seq_ms


def test_multiprocessing_prime_counting() -> None:
    # Known exact count: there are 25 primes below 100
    assert count_primes_in_range((2, 100)) == 25
    chunks = split_ranges(100, 4)
    assert sum(count_primes_in_range(c) for c in chunks) == 25


def test_asyncio_bounded_batch_handles_timeout() -> None:
    results = asyncio.run(run_bounded_batch([0.01, 0.01, 0.2], max_concurrency=2, timeout_s=0.05))
    statuses = [r["status"] for r in results]
    assert statuses.count("ok") == 2
    assert statuses.count("timeout") == 1
