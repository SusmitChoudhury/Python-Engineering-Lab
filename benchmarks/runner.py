"""Registry mapping benchmark IDs to executable benchmark suite functions."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from benchmarks.suites import (
    bench_data_aggregation,
    bench_ml_classifiers,
    bench_queue_implementations,
    bench_searching_strategies,
    bench_slots_vs_dict,
    bench_sorting_algorithms,
    bench_topk_heap_vs_sort,
)

BENCHMARK_SUITES: dict[str, Callable[[], dict[str, Any]]] = {
    "ds-queue-comparison": bench_queue_implementations,
    "ds-topk-comparison": bench_topk_heap_vs_sort,
    "algo-search-comparison": bench_searching_strategies,
    "algo-sorting-comparison": bench_sorting_algorithms,
    "internals-slots-memory": bench_slots_vs_dict,
    "data-groupby-comparison": bench_data_aggregation,
    "ml-classifier-latency": bench_ml_classifiers,
}
