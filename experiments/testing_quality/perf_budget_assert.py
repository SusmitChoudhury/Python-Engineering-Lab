"""Tail-latency (p50/p95/p99) performance budget assertion gate."""

from __future__ import annotations

import math
import time
from collections.abc import Callable
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-030",
    "title": "Perf Budget Assert",
    "category": "testing_quality",
    "problem_statement": (
        "Benchmark a callable across warmup and measured iterations, compute nearest-rank "
        "p50/p95/p99 latencies in milliseconds, and assert compliance against a p95 budget."
    ),
    "explanation": (
        "Average latency hides tail spikes caused by GC pauses or worst-case inputs. "
        "Nearest-rank percentiles require no distributional assumptions and enforce clear "
        "SLA contracts for latency-sensitive helpers."
    ),
    "time_complexity": "O(R log R) for R measured runs",
    "space_complexity": "O(R) latency sample list",
    "applications": [
        "Enforcing SLA budgets on JSON parsing or search queries",
        "Benchmark smoke gates inside unit test suites",
        "Comparing tail behavior before and after algorithmic tuning",
    ],
    "limitations": [
        "Shared CI machines exhibit occasional OS preemption spikes.",
        "Micro-benchmarks under 0.1ms are sensitive to timer resolution.",
    ],
    "example_input": "Sorting 2000 integers over 25 runs with p95 budget 25.0ms",
    "example_output": "p50, p95, p99 latencies and within_budget assertion flag",
}


def percentile(values: list[float], pct: float) -> float:
    """Compute nearest-rank percentile for pct in (0, 100]."""
    if not values:
        raise ValueError("values must be non-empty")
    if not (0.0 < pct <= 100.0):
        raise ValueError("pct must be in (0, 100]")
    ordered = sorted(values)
    idx = max(0, math.ceil((pct / 100.0) * len(ordered)) - 1)
    return ordered[idx]


def assert_perf_budget(
    fn: Callable[[], Any],
    *,
    p95_budget_ms: float,
    runs: int = 25,
    warmup: int = 3,
) -> dict[str, Any]:
    """Measure fn latencies and verify nearest-rank p95 <= p95_budget_ms."""
    for _ in range(warmup):
        fn()
    samples_ms: list[float] = []
    for _ in range(runs):
        t0 = time.perf_counter()
        fn()
        samples_ms.append((time.perf_counter() - t0) * 1000.0)
    p50 = percentile(samples_ms, 50.0)
    p95 = percentile(samples_ms, 95.0)
    p99 = percentile(samples_ms, 99.0)
    return {
        "runs": runs,
        "p50_ms": round(p50, 4),
        "p95_ms": round(p95, 4),
        "p99_ms": round(p99, 4),
        "budget_ms": p95_budget_ms,
        "within_budget": p95 <= p95_budget_ms,
    }


def run_experiment() -> dict:
    data = list(range(2000, 0, -1))
    res = assert_perf_budget(lambda: sorted(data), p95_budget_ms=25.0, runs=25, warmup=3)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"items": 2000, "runs": 25, "p95_budget_ms": 25.0},
        metrics=res,
        observations=[
            f"p50={res['p50_ms']}ms, p95={res['p95_ms']}ms, p99={res['p99_ms']}ms across 25 runs.",
            f"Within {res['budget_ms']}ms p95 budget: {res['within_budget']}.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
