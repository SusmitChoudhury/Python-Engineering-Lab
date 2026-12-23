"""Real comparative benchmark implementations across all engineering categories."""

from __future__ import annotations

import random
from typing import Any

import numpy as np
import pandas as pd
from experiments.algorithms.searching import (
    binary_search,
    exponential_search,
    jump_search,
    linear_search,
)
from experiments.algorithms.sorting import heapsort, insertion_sort, merge_sort, quicksort_3way
from experiments.data_structures.heap import MinHeap, top_k_largest
from experiments.data_structures.queue_impl import CircularQueue
from experiments.ml_engineering.classification import (
    GaussianNaiveBayesNP,
    KNNClassifierNP,
    LogisticRegressionNP,
    generate_binary_dataset,
)
from experiments.ml_engineering.preprocessing import StandardScalerNP, stratified_train_test_split
from experiments.python_internals.memory_management import RegularRecord, SlottedRecord
from lab.benchmark import measure_callable


def bench_queue_implementations() -> dict[str, Any]:
    sizes = [500, 2000, 5000]
    measurements: list[dict[str, Any]] = []
    for n in sizes:
        def _list_queue(size: int = n) -> int:
            q: list[int] = []
            for i in range(size):
                q.append(i)
            total = 0
            while q:
                total += q.pop(0)
            return total

        def _ring_queue(size: int = n) -> int:
            q: CircularQueue[int] = CircularQueue(capacity=max(16, size))
            for i in range(size):
                q.enqueue(i)
            total = 0
            while q:
                total += q.dequeue()
            return total

        def _stdlib_deque(size: int = n) -> int:
            from collections import deque

            q: deque[int] = deque()
            for i in range(size):
                q.append(i)
            total = 0
            while q:
                total += q.popleft()
            return total

        measurements.append(measure_callable("list.pop(0)", _list_queue, input_size=n, iterations=5, warmup=1))
        measurements.append(measure_callable("CircularQueue (Python)", _ring_queue, input_size=n, iterations=5, warmup=1))
        measurements.append(measure_callable("collections.deque (C)", _stdlib_deque, input_size=n, iterations=5, warmup=1))

    largest = [m for m in measurements if m["input_size"] == max(sizes)]
    fastest = min(largest, key=lambda m: float(m["mean_ms"]))
    slowest = max(largest, key=lambda m: float(m["mean_ms"]))
    ratio = round(float(slowest["mean_ms"]) / max(1e-9, float(fastest["mean_ms"])), 2)
    return {
        "id": "ds-queue-comparison",
        "title": "FIFO Queue Implementations: list vs Ring Buffer vs deque",
        "category": "data_structures",
        "description": (
            "Measures enqueue + dequeue latency across Python list.pop(0) (O(n) shift), "
            "custom CircularQueue ring buffer (O(1)), and C-backed collections.deque (O(1))."
        ),
        "measurements": measurements,
        "observations": [
            f"At n={max(sizes):,}, {fastest['implementation']} was fastest ({fastest['mean_ms']:.4f} ms mean), {ratio}x faster than {slowest['implementation']} ({slowest['mean_ms']:.4f} ms).",
            "At moderate n (<=5,000), CPython's C-level memmove in list.pop(0) can still beat pure-Python ring-buffer indexing overhead.",
        ],
    }


def bench_searching_strategies() -> dict[str, Any]:
    sizes = [10_000, 50_000, 150_000]
    measurements: list[dict[str, Any]] = []
    for n in sizes:
        data = list(range(0, n * 2, 2))
        targets = [data[int(n * f)] for f in (0.15, 0.45, 0.75, 0.92)]

        def _lin(arr: list[int] = data, ts: list[int] = targets) -> int:
            return sum(linear_search(arr, t) for t in ts)

        def _jump(arr: list[int] = data, ts: list[int] = targets) -> int:
            return sum(jump_search(arr, t) for t in ts)

        def _exp(arr: list[int] = data, ts: list[int] = targets) -> int:
            return sum(exponential_search(arr, t) for t in ts)

        def _bin(arr: list[int] = data, ts: list[int] = targets) -> int:
            return sum(binary_search(arr, t) for t in ts)

        measurements.append(measure_callable("Linear Search", _lin, input_size=n, iterations=5, warmup=1))
        measurements.append(measure_callable("Jump Search", _jump, input_size=n, iterations=5, warmup=1))
        measurements.append(measure_callable("Exponential Search", _exp, input_size=n, iterations=5, warmup=1))
        measurements.append(measure_callable("Binary Search", _bin, input_size=n, iterations=5, warmup=1))

    return {
        "id": "algo-search-comparison",
        "title": "Searching Algorithms: Linear vs Jump vs Exponential vs Binary",
        "category": "algorithms",
        "description": (
            "Compares four search implementations querying four targets across sorted integer "
            "arrays ranging from 10,000 to 150,000 elements."
        ),
        "measurements": measurements,
        "observations": [
            "Binary and exponential searches remain sub-millisecond even at 150,000 sorted elements.",
            "Linear search scales linearly with input size and dominates total runtime at n=150,000.",
        ],
    }


def bench_sorting_algorithms() -> dict[str, Any]:
    sizes = [400, 900, 1600]
    measurements: list[dict[str, Any]] = []
    for n in sizes:
        rng = random.Random(100 + n)
        dataset = [rng.randint(0, 5000) for _ in range(n)]

        def _ins(d: list[int] = dataset) -> list[int]:
            return insertion_sort(d)

        def _mrg(d: list[int] = dataset) -> list[int]:
            return merge_sort(d)

        def _qs(d: list[int] = dataset) -> list[int]:
            return quicksort_3way(d, seed=7)

        def _hs(d: list[int] = dataset) -> list[int]:
            return heapsort(d)

        def _tim(d: list[int] = dataset) -> list[int]:
            return sorted(d)

        measurements.append(measure_callable("Insertion Sort", _ins, input_size=n, iterations=5, warmup=1))
        measurements.append(measure_callable("Merge Sort", _mrg, input_size=n, iterations=5, warmup=1))
        measurements.append(measure_callable("Quicksort (3-way)", _qs, input_size=n, iterations=5, warmup=1))
        measurements.append(measure_callable("Heapsort", _hs, input_size=n, iterations=5, warmup=1))
        measurements.append(measure_callable("CPython Timsort", _tim, input_size=n, iterations=5, warmup=1))

    return {
        "id": "algo-sorting-comparison",
        "title": "Sorting Algorithms: Pure Python Sorts vs CPython Timsort",
        "category": "algorithms",
        "description": (
            "Benchmarks Insertion, Merge, 3-way Quicksort, and Heapsort against built-in "
            "sorted() (C-implemented Timsort) on seeded random integer arrays."
        ),
        "measurements": measurements,
        "observations": [
            "Quadratic growth makes Insertion Sort fall sharply behind O(n log n) algorithms beyond n=400.",
            "Built-in Timsort outperforms pure-Python O(n log n) sorts significantly due to C execution overhead.",
        ],
    }


def bench_slots_vs_dict() -> dict[str, Any]:
    sizes = [10_000, 30_000, 60_000]
    measurements: list[dict[str, Any]] = []
    for n in sizes:
        def _alloc_reg(count: int = n) -> list[RegularRecord]:
            return [RegularRecord(i, i + 1, i + 2) for i in range(count)]

        def _alloc_slot(count: int = n) -> list[SlottedRecord]:
            return [SlottedRecord(i, i + 1, i + 2) for i in range(count)]

        measurements.append(measure_callable("Regular class (__dict__)", _alloc_reg, input_size=n, iterations=5, warmup=1))
        measurements.append(measure_callable("Slotted class (__slots__)", _alloc_slot, input_size=n, iterations=5, warmup=1))

    largest = [m for m in measurements if m["input_size"] == max(sizes)]
    reg = next(m for m in largest if "__dict__" in m["implementation"])
    slt = next(m for m in largest if "__slots__" in m["implementation"])
    mem_pct = round(((float(reg["peak_memory_kb"]) - float(slt["peak_memory_kb"])) / float(reg["peak_memory_kb"])) * 100.0, 1)
    faster_label = slt["implementation"] if slt["mean_ms"] < reg["mean_ms"] else reg["implementation"]
    mem_verb = "reduced" if mem_pct >= 0 else "increased"
    return {
        "id": "internals-slots-memory",
        "title": "Object Layout: __dict__ vs __slots__ Allocation & Memory",
        "category": "python_internals",
        "description": (
            "Measures allocation latency and peak tracemalloc heap memory for 10k-60k "
            "three-attribute records with standard __dict__ versus fixed __slots__."
        ),
        "measurements": measurements,
        "observations": [
            f"At n={max(sizes):,}, __slots__ {mem_verb} peak traced heap by {abs(mem_pct):.1f}% ({reg['peak_memory_kb']:.1f} KB vs {slt['peak_memory_kb']:.1f} KB).",
            f"On this Python build, {faster_label} achieved the lower mean allocation latency ({min(reg['mean_ms'], slt['mean_ms']):.2f} ms vs {max(reg['mean_ms'], slt['mean_ms']):.2f} ms).",
        ],
    }


def bench_data_aggregation() -> dict[str, Any]:
    sizes = [5_000, 20_000, 50_000]
    measurements: list[dict[str, Any]] = []
    for n in sizes:
        rng = np.random.default_rng(77 + n)
        services = np.array(["auth-api", "billing", "ingest", "search", "worker"])
        svc_col = rng.choice(services, size=n)
        lat_col = rng.gamma(shape=2.5, scale=35.0, size=n)
        rows = list(zip(svc_col.tolist(), lat_col.tolist(), strict=False))
        df = pd.DataFrame({"service": svc_col, "latency_ms": lat_col})

        def _pure_python_agg(data: list[tuple[str, float]] = rows) -> dict[str, float]:
            sums: dict[str, float] = {}
            counts: dict[str, int] = {}
            for s, v in data:
                sums[s] = sums.get(s, 0.0) + v
                counts[s] = counts.get(s, 0) + 1
            return {s: sums[s] / counts[s] for s in sums}

        def _pandas_agg(frame: pd.DataFrame = df) -> dict[str, float]:
            series = frame.groupby("service")["latency_ms"].mean()
            return {str(k): float(v) for k, v in series.items()}

        def _numpy_agg(s_arr: np.ndarray = svc_col, l_arr: np.ndarray = lat_col) -> dict[str, float]:
            uniq, inv = np.unique(s_arr, return_inverse=True)
            sums = np.bincount(inv, weights=l_arr)
            counts = np.bincount(inv)
            return dict(zip(uniq.tolist(), (sums / counts).tolist(), strict=False))

        measurements.append(measure_callable("Pure Python dict loop", _pure_python_agg, input_size=n, iterations=5, warmup=1))
        measurements.append(measure_callable("Pandas groupby().mean()", _pandas_agg, input_size=n, iterations=5, warmup=1))
        measurements.append(measure_callable("NumPy bincount vectorized", _numpy_agg, input_size=n, iterations=5, warmup=1))

    largest = [m for m in measurements if m["input_size"] == max(sizes)]
    fastest = min(largest, key=lambda m: float(m["mean_ms"]))
    leanest = min(largest, key=lambda m: float(m["peak_memory_kb"]))
    return {
        "id": "data-groupby-comparison",
        "title": "Grouped Aggregation: Pure Python vs Pandas vs NumPy",
        "category": "data_engineering",
        "description": (
            "Compares computing per-service mean latency across 5,000 to 50,000 synthetic "
            "event records using Python dicts, Pandas groupby, and NumPy bincount."
        ),
        "measurements": measurements,
        "observations": [
            f"At n={max(sizes):,}, {fastest['implementation']} recorded the lowest mean latency ({fastest['mean_ms']:.4f} ms).",
            f"Lowest peak Python traced heap at n={max(sizes):,} belonged to {leanest['implementation']} ({leanest['peak_memory_kb']:.2f} KB; excludes external C buffers).",
        ],
    }


def bench_ml_classifiers() -> dict[str, Any]:
    n = 1200
    X, y = generate_binary_dataset(n, seed=99)
    X_tr, X_te, y_tr, _y_te = stratified_train_test_split(X, y, test_size=0.25, seed=99)
    scaler = StandardScalerNP()
    X_tr_s = scaler.fit_transform(X_tr)
    X_te_s = scaler.transform(X_te)

    def _fit_pred_lr() -> np.ndarray:
        return LogisticRegressionNP(lr=0.15, epochs=300, l2=0.1).fit(X_tr_s, y_tr).predict_proba(X_te_s)

    def _fit_pred_nb() -> np.ndarray:
        return GaussianNaiveBayesNP().fit(X_tr_s, y_tr).predict_proba(X_te_s)

    def _fit_pred_knn() -> np.ndarray:
        return KNNClassifierNP(k=7).fit(X_tr_s, y_tr).predict_proba(X_te_s)

    measurements = [
        measure_callable("Logistic Regression (GD)", _fit_pred_lr, input_size=n, iterations=7, warmup=1),
        measure_callable("Gaussian Naive Bayes", _fit_pred_nb, input_size=n, iterations=7, warmup=1),
        measure_callable("k-NN (k=7 vectorized)", _fit_pred_knn, input_size=n, iterations=7, warmup=1),
    ]

    return {
        "id": "ml-classifier-latency",
        "title": "Classifier Fit + Predict Latency (Pure NumPy Models)",
        "category": "ml_engineering",
        "description": (
            "Measures combined training and holdout inference wall time and peak Python heap "
            "memory across Logistic Regression, Gaussian Naive Bayes, and vectorized k-NN on 1,200 samples."
        ),
        "measurements": measurements,
        "observations": [
            "Gaussian Naive Bayes requires a single closed-form pass for class means and variances.",
            "Vectorized k-NN shifts memory cost to the pairwise (m x n x d) distance tensor during prediction.",
        ],
    }


def bench_topk_heap_vs_sort() -> dict[str, Any]:
    n = 40_000
    k = 10
    rng = random.Random(55)
    dataset = [rng.randint(0, 1_000_000) for _ in range(n)]

    measurements = [
        measure_callable("Full sort slice (sorted)", lambda: sorted(dataset, reverse=True)[:k], input_size=n, iterations=7, warmup=1),
        measure_callable("Custom MinHeap top-k", lambda: top_k_largest(dataset, k), input_size=n, iterations=7, warmup=1),
        measure_callable("Custom MinHeap build+pop", lambda: [h.pop() for h in [MinHeap(dataset)] for _ in range(k)], input_size=n, iterations=5, warmup=1),
    ]
    return {
        "id": "ds-topk-comparison",
        "title": "Top-K Selection (k=10): Full Sort vs Bounded MinHeap",
        "category": "data_structures",
        "description": (
            "Compares retrieving the top 10 largest values from 40,000 integers using full sorting "
            "versus bounded O(n log k) MinHeap streaming."
        ),
        "measurements": measurements,
        "observations": [
            "Bounded MinHeap keeps auxiliary memory proportional to k rather than n.",
            "CPython's C-implemented sorted() can still outpace pure-Python heap sifts at moderate n.",
        ],
    }
