# Benchmark Report: Sorting Algorithms: Pure Python Sorts vs CPython Timsort

- **Benchmark ID:** `algo-sorting-comparison`
- **Category:** `algorithms`
- **Executed At (UTC):** `2026-12-23T06:48:53.022833+00:00`
- **Environment:** Python `3.13.7` · NumPy `2.3.4` · Pandas `2.3.3` · Windows-11-10.0.26300-SP0 (16 CPUs)

## Objective

Benchmarks Insertion, Merge, 3-way Quicksort, and Heapsort against built-in sorted() (C-implemented Timsort) on seeded random integer arrays.

## Measurements

| Implementation | Input Size | Iterations | Mean (ms) | Median (ms) | P95 (ms) | Std Dev (ms) | Peak Mem (KB) | Speedup vs Slowest |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Insertion Sort | 400 | 5 | 4.7224 | 4.6196 | 5.1487 | 0.3281 | 3.32 | 1.00x |
| Merge Sort | 400 | 5 | 1.0120 | 1.0172 | 1.2536 | 0.1623 | 18.66 | 4.67x |
| Quicksort (3-way) | 400 | 5 | 0.9958 | 1.0434 | 1.1048 | 0.1007 | 7.85 | 4.74x |
| Heapsort | 400 | 5 | 1.0383 | 1.0558 | 1.1270 | 0.0888 | 3.61 | 4.55x |
| CPython Timsort | 400 | 5 | 0.0334 | 0.0260 | 0.0567 | 0.0144 | 3.25 | 141.39x |
| Insertion Sort | 900 | 5 | 23.0056 | 23.8009 | 24.8143 | 2.1629 | 7.22 | 1.00x |
| Merge Sort | 900 | 5 | 2.2798 | 2.1279 | 3.3499 | 0.6815 | 34.68 | 10.09x |
| Quicksort (3-way) | 900 | 5 | 3.2651 | 2.7377 | 4.3455 | 0.8916 | 12.48 | 7.05x |
| Heapsort | 900 | 5 | 4.4286 | 4.4624 | 5.2791 | 0.6387 | 7.51 | 5.19x |
| CPython Timsort | 900 | 5 | 0.1247 | 0.1144 | 0.1769 | 0.0330 | 10.62 | 184.49x |
| Insertion Sort | 1,600 | 5 | 134.5439 | 133.3419 | 144.5145 | 6.6439 | 12.69 | 1.00x |
| Merge Sort | 1,600 | 5 | 7.4691 | 6.9634 | 9.6251 | 1.4585 | 56.95 | 18.01x |
| Quicksort (3-way) | 1,600 | 5 | 8.3226 | 8.5062 | 8.5550 | 0.3228 | 19.23 | 16.17x |
| Heapsort | 1,600 | 5 | 5.6993 | 5.6169 | 6.5752 | 0.6440 | 12.98 | 23.61x |
| CPython Timsort | 1,600 | 5 | 0.1625 | 0.1637 | 0.1987 | 0.0338 | 18.86 | 827.96x |

## Technical Observations

- Quadratic growth makes Insertion Sort fall sharply behind O(n log n) algorithms beyond n=400.
- Built-in Timsort outperforms pure-Python O(n log n) sorts significantly due to C execution overhead.

## Visual Comparison

![Sorting Algorithms: Pure Python Sorts vs CPython Timsort](algo-sorting-comparison.png)

## Methodology Notes

- Measured using `time.perf_counter_ns()` after explicit warmup iterations and garbage collection.
- Peak Python heap allocation captured with `tracemalloc` in an isolated run (excludes C-level buffers outside Python allocator).
- All numbers represent real executions in the recorded environment above; no synthetic estimates are used.
