"""Thread-safe concurrency using ThreadPoolExecutor, Locks, and producer-consumer queues."""

from __future__ import annotations

import threading
import time
from concurrent.futures import ThreadPoolExecutor

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-006",
    "title": "Multithreading & Synchronization",
    "category": "python_internals",
    "problem_statement": (
        "Accelerate blocking I/O-bound workloads safely using ThreadPoolExecutor while "
        "preventing lost-update race conditions with explicit mutex synchronization."
    ),
    "explanation": (
        "In CPython, I/O waits release the GIL, allowing threads to overlap latency "
        "efficiently. Shared mutable state still requires threading.Lock to preserve "
        "atomic read-modify-write invariants across concurrent workers."
    ),
    "time_complexity": "Wall-clock ~ ceil(tasks / max_workers) * latency for I/O waits",
    "space_complexity": "O(max_workers) OS thread stacks",
    "applications": [
        "Concurrent HTTP / REST API fetches",
        "Parallel file stat/hash scanning",
        "Background telemetry flush workers",
    ],
    "limitations": [
        "CPython's GIL prevents true multi-core speedup for pure-Python CPU-bound loops.",
        "Shared mutable state risks deadlocks if lock ordering is inconsistent.",
    ],
    "example_input": "12 simulated 20ms I/O tasks across 6 worker threads",
    "example_output": "concurrent latency markedly lower than sequential; exact counter=4000",
}


class SafeCounter:
    def __init__(self) -> None:
        self._value = 0
        self._lock = threading.Lock()

    def increment(self, amount: int = 1) -> None:
        with self._lock:
            self._value += amount

    @property
    def value(self) -> int:
        with self._lock:
            return self._value


def _simulated_io(latency_s: float, item_id: int) -> int:
    time.sleep(latency_s)
    return item_id * 2


def run_io_batch(task_count: int = 12, latency_s: float = 0.015, workers: int = 6) -> tuple[float, float, list[int]]:
    t0 = time.perf_counter()
    seq_results = [_simulated_io(latency_s, i) for i in range(task_count)]
    seq_ms = (time.perf_counter() - t0) * 1000.0

    t1 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        conc_results = list(pool.map(lambda i: _simulated_io(latency_s, i), range(task_count)))
    conc_ms = (time.perf_counter() - t1) * 1000.0
    assert seq_results == conc_results
    return round(seq_ms, 2), round(conc_ms, 2), conc_results


def verify_locked_counter(threads: int = 8, increments_each: int = 500) -> int:
    counter = SafeCounter()

    def worker() -> None:
        for _ in range(increments_each):
            counter.increment()

    pool = [threading.Thread(target=worker) for _ in range(threads)]
    for t in pool:
        t.start()
    for t in pool:
        t.join()
    return counter.value


def run_experiment() -> dict:
    seq_ms, conc_ms, results = run_io_batch(task_count=12, latency_s=0.015, workers=6)
    expected_count = 8 * 500
    actual_count = verify_locked_counter(8, 500)

    return build_result(
        task_id="PI-006",
        title=EXPERIMENT_META["title"],
        parameters={"io_tasks": 12, "workers": 6, "simulated_latency_ms": 15},
        metrics={
            "sequential_ms": seq_ms,
            "threaded_ms": conc_ms,
            "speedup": round(seq_ms / conc_ms, 2) if conc_ms > 0 else 0.0,
            "tasks_completed": len(results),
            "locked_counter_exact": actual_count == expected_count,
            "locked_counter_value": actual_count,
        },
        observations=[
            f"ThreadPoolExecutor(6) ran 12 I/O-bound tasks in {conc_ms:.1f} ms vs {seq_ms:.1f} ms sequentially.",
            f"Lock-guarded counter reached exact expected value {actual_count} with zero lost updates.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
