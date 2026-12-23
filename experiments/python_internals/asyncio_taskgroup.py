"""Structured concurrency with asyncio.TaskGroup and bounded queue backpressure."""

from __future__ import annotations

import asyncio

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-025",
    "title": "asyncio.TaskGroup and Bounded Queue",
    "category": "python_internals",
    "problem_statement": (
        "Coordinate concurrent producers and consumers with bounded memory pressure "
        "and strict structured-concurrency lifetime guarantees."
    ),
    "explanation": (
        "asyncio.TaskGroup ensures every spawned child task finishes before exiting "
        "the async with block and cancels siblings on failure. Pairing it with a "
        "bounded asyncio.Queue applies backpressure so fast producers pause until consumers drain."
    ),
    "time_complexity": "O(N) queue puts/gets for N items",
    "space_complexity": "O(C) queue buffer for capacity C",
    "applications": [
        "Streaming ETL ingestion with bounded in-flight memory",
        "Structured async fan-out/fan-in microservice orchestrators",
        "Rate-smoothed webhook or message-broker workers",
    ],
    "limitations": [
        "An unhandled child error cancels all peer tasks in the TaskGroup and raises ExceptionGroup.",
        "Queue backpressure only coordinates tasks on the same event loop.",
    ],
    "example_input": "item_count=12, queue_maxsize=3, workers=2",
    "example_output": "all 12 processed, max_observed_depth <= 3, exact sum preserved",
}


async def run_bounded_pipeline(
    item_count: int = 12,
    *,
    queue_maxsize: int = 3,
    workers: int = 2,
) -> dict[str, int]:
    """Run one producer and multiple consumers inside an asyncio.TaskGroup."""
    if item_count < 0 or queue_maxsize <= 0 or workers <= 0:
        raise ValueError("item_count >= 0, queue_maxsize > 0, and workers > 0 required")
    queue: asyncio.Queue[int | None] = asyncio.Queue(maxsize=queue_maxsize)
    processed: list[int] = []
    max_depth = 0

    async def producer() -> None:
        nonlocal max_depth
        for item in range(1, item_count + 1):
            await queue.put(item)
            max_depth = max(max_depth, queue.qsize())
        for _ in range(workers):
            await queue.put(None)

    async def consumer() -> None:
        while True:
            item = await queue.get()
            try:
                if item is None:
                    return
                await asyncio.sleep(0.001)
                processed.append(item * item)
            finally:
                queue.task_done()

    async with asyncio.TaskGroup() as tg:
        tg.create_task(producer())
        for _ in range(workers):
            tg.create_task(consumer())

    return {
        "items_processed": len(processed),
        "sum_of_squares": sum(processed),
        "max_observed_depth": max_depth,
        "queue_maxsize": queue_maxsize,
    }


def run_experiment() -> dict:
    report = asyncio.run(run_bounded_pipeline(item_count=12, queue_maxsize=3, workers=2))
    expected_sum = sum(i * i for i in range(1, 13))
    return build_result(
        task_id="PI-025",
        title=str(EXPERIMENT_META["title"]),
        parameters={"item_count": 12, "queue_maxsize": 3, "workers": 2},
        metrics={**report, "exact_sum_match": report["sum_of_squares"] == expected_sum},
        observations=[
            f"Bounded queue capped observed depth at {report['max_observed_depth']} (limit 3).",
            "TaskGroup joined producer and both consumer tasks cleanly via sentinel shutdown.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
