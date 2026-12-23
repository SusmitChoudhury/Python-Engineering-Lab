"""Composable decorators: retry with backoff, TTL cache, and call instrumentation."""

from __future__ import annotations

import functools
import time
from collections import OrderedDict
from collections.abc import Callable
from typing import Any, ParamSpec, TypeVar

from experiments._base import build_result, emit_json

P = ParamSpec("P")
R = TypeVar("R")

EXPERIMENT_META = {
    "id": "PI-001",
    "title": "Parameterized Engineering Decorators",
    "category": "python_internals",
    "problem_statement": (
        "Encapsulate cross-cutting reliability concerns—retry with backoff, bounded TTL "
        "memoization, and latency instrumentation—without cluttering core business logic."
    ),
    "explanation": (
        "Decorators wrap callables while preserving metadata via functools.wraps. "
        "The bounded TTL cache combines OrderedDict LRU eviction with monotonic expiry "
        "timestamps so stale entries are purged deterministically without wall-clock jumps."
    ),
    "time_complexity": "cache lookup/eviction O(1); retry O(max_attempts)",
    "space_complexity": "O(maxsize) bounded cache storage",
    "applications": [
        "Resilient HTTP/database client wrappers",
        "Deterministic function latency tracing",
        "Expiring in-process configuration caches",
    ],
    "limitations": [
        "TTL cache keys must be hashable (tuples/primitives).",
        "Stacking multiple decorators adds small per-call Python frame overhead.",
    ],
    "example_input": "flaky_fn failing twice then returning 'ok'; ttl_cache(maxsize=2, ttl=5.0)",
    "example_output": "attempts=3, result='ok', cache_hits=2",
}


def retry(
    max_attempts: int = 3,
    *,
    delay_seconds: float = 0.0,
    exceptions: tuple[type[BaseException], ...] = (Exception,),
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    if max_attempts < 1:
        raise ValueError("max_attempts must be >= 1")

    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            last_exc: BaseException | None = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as exc:
                    last_exc = exc
                    if attempt < max_attempts and delay_seconds > 0:
                        time.sleep(delay_seconds * attempt)
            assert last_exc is not None
            raise last_exc

        return wrapper

    return decorator


def ttl_lru_cache(maxsize: int = 64, ttl_seconds: float = 30.0) -> Callable[[Callable[P, R]], Callable[P, R]]:
    if maxsize <= 0:
        raise ValueError("maxsize must be positive")

    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        store: OrderedDict[tuple[Any, ...], tuple[float, R]] = OrderedDict()
        stats = {"hits": 0, "misses": 0, "evictions": 0}

        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            key = (args, tuple(sorted(kwargs.items())))
            now = time.monotonic()
            if key in store:
                expires_at, val = store[key]
                if now < expires_at:
                    store.move_to_end(key)
                    stats["hits"] += 1
                    return val
                del store[key]
            stats["misses"] += 1
            result = func(*args, **kwargs)
            store[key] = (now + ttl_seconds, result)
            while len(store) > maxsize:
                store.popitem(last=False)
                stats["evictions"] += 1
            return result

        wrapper.cache_stats = stats  # type: ignore[attr-defined]
        wrapper.cache_clear = store.clear  # type: ignore[attr-defined]
        return wrapper

    return decorator


def timed(record_list: list[float]) -> Callable[[Callable[P, R]], Callable[P, R]]:
    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            start = time.perf_counter_ns()
            try:
                return func(*args, **kwargs)
            finally:
                record_list.append((time.perf_counter_ns() - start) / 1_000_000.0)

        return wrapper

    return decorator


def run_experiment() -> dict:
    attempts = 0
    timings: list[float] = []

    @timed(timings)
    @retry(max_attempts=3, delay_seconds=0.0, exceptions=(RuntimeError,))
    def flaky_operation() -> str:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise RuntimeError("transient error")
        return "recovered"

    @ttl_lru_cache(maxsize=2, ttl_seconds=60.0)
    def expensive_square(x: int) -> int:
        return x * x

    retry_res = flaky_operation()
    vals = [expensive_square(2), expensive_square(3), expensive_square(2), expensive_square(4), expensive_square(2)]
    stats = expensive_square.cache_stats  # type: ignore[attr-defined]

    return build_result(
        task_id="PI-001",
        title=EXPERIMENT_META["title"],
        parameters={"max_attempts": 3, "cache_maxsize": 2, "calls": len(vals)},
        metrics={
            "retry_result": retry_res,
            "retry_attempts": attempts,
            "cache_hits": stats["hits"],
            "cache_misses": stats["misses"],
            "cache_evictions": stats["evictions"],
            "metadata_preserved": flaky_operation.__name__ == "flaky_operation",
            "recorded_timing_ms": round(timings[0], 4),
        },
        observations=[
            "retry() recovered on attempt 3 while functools.wraps preserved the wrapped function name.",
            f"Bounded LRU cache recorded {stats['hits']} hits, {stats['misses']} misses, and {stats['evictions']} evictions.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
