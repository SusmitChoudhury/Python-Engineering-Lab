# Benchmark Report: Top-K Selection (k=10): Full Sort vs Bounded MinHeap

- **Benchmark ID:** `ds-topk-comparison`
- **Category:** `data_structures`
- **Executed At (UTC):** `2026-12-24T10:57:04.875405+00:00`
- **Environment:** Python `3.12.16` · NumPy `2.5.5` · Pandas `2.3.3` · Linux-7.0.0-1024-azure-x86_64-with-glibc2.43 (4 CPUs)

## Objective

Compares retrieving the top 10 largest values from 40,000 integers using full sorting versus bounded O(n log k) MinHeap streaming.

## Measurements

| Implementation | Input Size | Iterations | Mean (ms) | Median (ms) | P95 (ms) | Std Dev (ms) | Peak Mem (KB) | Speedup vs Slowest |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Full sort slice (sorted) | 40,000 | 7 | 4.8019 | 4.7869 | 4.8622 | 0.0550 | 468.88 | 1.71x |
| Custom MinHeap top-k | 40,000 | 7 | 4.5464 | 4.5445 | 4.6229 | 0.0447 | 0.54 | 1.80x |
| Custom MinHeap build+pop | 40,000 | 5 | 8.2045 | 8.2226 | 8.4557 | 0.1663 | 313.19 | 1.00x |

## Technical Observations

- Bounded MinHeap keeps auxiliary memory proportional to k rather than n.
- CPython's C-implemented sorted() can still outpace pure-Python heap sifts at moderate n.

## Visual Comparison

![Top-K Selection (k=10): Full Sort vs Bounded MinHeap](ds-topk-comparison.png)

## Methodology Notes

- Measured using `time.perf_counter_ns()` after explicit warmup iterations and garbage collection.
- Peak Python heap allocation captured with `tracemalloc` in an isolated run (excludes C-level buffers outside Python allocator).
- All numbers represent real executions in the recorded environment above; no synthetic estimates are used.
