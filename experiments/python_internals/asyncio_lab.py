"""Asyncio cooperative concurrency with Semaphore rate limiting and timeouts."""

from __future__ import annotations

import asyncio
import time

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-008",
    "title": "Asyncio Bounded Concurrency",
    "category": "python_internals",
    "problem_statement": (
        "Orchestrate high-concurrency I/O tasks on a single event loop with bounded "
        "in-flight parallelism (asyncio.Semaphore) and explicit per-task timeouts."
    ),
    "explanation": (
        "Unlike threads, coroutines switch cooperatively at await points with minimal "
        "memory overhead per task. Wrapping asyncio.wait_for inside a semaphore prevents "
        "unbounded fan-out from overwhelming downstream APIs or exhausting file descriptors."
    ),
    "time_complexity": "Wall-clock ~ ceil(N / max_concurrency) * latency",
    "space_complexity": "O(N) lightweight coroutine frames",
    "applications": [
        "Rate-limited REST API scrapers & webhook dispatchers",
        "Async health checks across many endpoints",
        "Streaming WebSocket / message-broker consumers",
    ],
    "limitations": [
        "Any blocking synchronous call stalls the entire event loop.",
        "CPU-heavy tasks must be offloaded to executors.",
    ],
    "example_input": "20 async jobs (15ms each) with Semaphore(5) and 1 timeout job",
    "example_output": "19 succeeded, 1 timed_out cleanly without crashing batch",
}


async def _fetch_simulated(job_id: int, delay_s: float) -> dict[str, object]:
    await asyncio.sleep(delay_s)
    return {"job_id": job_id, "status": "ok"}


async def run_bounded_batch(
    delays: list[float],
    *,
    max_concurrency: int = 5,
    timeout_s: float = 0.08,
) -> list[dict[str, object]]:
    sem = asyncio.Semaphore(max_concurrency)

    async def _guarded(idx: int, delay_s: float) -> dict[str, object]:
        async with sem:
            try:
                return await asyncio.wait_for(_fetch_simulated(idx, delay_s), timeout=timeout_s)
            except TimeoutError:
                return {"job_id": idx, "status": "timeout"}

    return list(await asyncio.gather(*(_guarded(i, d) for i, d in enumerate(delays))))


def run_experiment() -> dict:
    delays = [0.015] * 14 + [0.25]  # last job intentionally exceeds timeout
    t0 = time.perf_counter()
    results = asyncio.run(run_bounded_batch(delays, max_concurrency=5, timeout_s=0.06))
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    ok_count = sum(1 for r in results if r["status"] == "ok")
    timeout_count = sum(1 for r in results if r["status"] == "timeout")

    return build_result(
        task_id="PI-008",
        title=EXPERIMENT_META["title"],
        parameters={"jobs": len(delays), "max_concurrency": 5, "timeout_ms": 60},
        metrics={
            "succeeded": ok_count,
            "timed_out": timeout_count,
            "elapsed_ms": round(elapsed_ms, 2),
        },
        observations=[
            f"Semaphore(5) completed {ok_count} jobs concurrently while isolating {timeout_count} timeout cleanly.",
            "Cooperative cancellation via asyncio.wait_for avoided stalling healthy sibling tasks.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
