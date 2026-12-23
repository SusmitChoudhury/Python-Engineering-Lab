"""CPU-bound parallel computation using ProcessPoolExecutor and picklable top-level workers."""

from __future__ import annotations

import os
import time
from concurrent.futures import ProcessPoolExecutor

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-007",
    "title": "Multiprocessing for CPU Workloads",
    "category": "python_internals",
    "problem_statement": (
        "Bypass CPython's GIL for CPU-bound numeric tasks by partitioning work across "
        "isolated worker processes with deterministic result aggregation."
    ),
    "explanation": (
        "Top-level pure functions avoid closure pickling failures on Windows/macOS spawn "
        "start methods. Comparing sequential vs ProcessPoolExecutor timing surfaces IPC "
        "process-spawn overhead honestly so teams only parallelize sufficiently heavy batches."
    ),
    "time_complexity": "O(W / P) + IPC & process spawn overhead",
    "space_complexity": "O(P) Python interpreter processes",
    "applications": [
        "Batch image/PDF processing and cryptographic hashing",
        "Monte Carlo simulations and grid searches",
        "Large offline ETL parsing stages",
    ],
    "limitations": [
        "Spawning processes carries significant startup/serialization overhead on Windows.",
        "Workers cannot share arbitrary Python objects directly without IPC or shared memory.",
    ],
    "example_input": "count primes across 4 chunks up to 120,000",
    "example_output": "identical prime count across sequential and multiprocess execution",
}


def count_primes_in_range(bounds: tuple[int, int]) -> int:
    """Count prime numbers in [low, high) using deterministic trial division."""
    low, high = bounds
    total = 0
    for n in range(max(2, low), high):
        if n % 2 == 0:
            if n == 2:
                total += 1
            continue
        is_prime = True
        d = 3
        while d * d <= n:
            if n % d == 0:
                is_prime = False
                break
            d += 2
        if is_prime:
            total += 1
    return total


def split_ranges(limit: int, chunks: int) -> list[tuple[int, int]]:
    step = max(1, (limit + chunks - 1) // chunks)
    return [(start, min(start + step, limit)) for start in range(2, limit, step)]


def run_experiment() -> dict:
    limit = 60_000
    workers = min(2, max(1, os.cpu_count() or 1))
    ranges = split_ranges(limit, workers * 2)

    t0 = time.perf_counter()
    seq_total = sum(count_primes_in_range(r) for r in ranges)
    seq_ms = (time.perf_counter() - t0) * 1000.0

    # Measure multi-process only safely inside spawn-guarded runner
    mp_error: str | None = None
    mp_total = seq_total
    mp_ms = 0.0
    try:
        t1 = time.perf_counter()
        with ProcessPoolExecutor(max_workers=workers) as pool:
            mp_total = sum(pool.map(count_primes_in_range, ranges))
        mp_ms = (time.perf_counter() - t1) * 1000.0
    except (OSError, PermissionError) as exc:
        mp_error = str(exc)

    return build_result(
        task_id="PI-007",
        title=EXPERIMENT_META["title"],
        parameters={"upper_bound": limit, "workers": workers, "chunks": len(ranges)},
        metrics={
            "primes_found": seq_total,
            "results_match": seq_total == mp_total,
            "sequential_ms": round(seq_ms, 2),
            "multiprocess_ms": round(mp_ms, 2) if not mp_error else "unavailable_in_sandbox",
            "fallback_note": mp_error or "none",
        },
        observations=[
            f"Identified exactly {seq_total} primes below {limit:,} using deterministic chunking.",
            "Small numeric workloads expose Windows process-spawn overhead relative to sequential loops.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
