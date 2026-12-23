# Benchmark Report: FIFO Queue Implementations: list vs Ring Buffer vs deque

- **Benchmark ID:** `ds-queue-comparison`
- **Category:** `data_structures`
- **Executed At (UTC):** `2026-12-23T06:48:43.274819+00:00`
- **Environment:** Python `3.13.7` · NumPy `2.3.4` · Pandas `2.3.3` · Windows-11-10.0.26300-SP0 (16 CPUs)

## Objective

Measures enqueue + dequeue latency across Python list.pop(0) (O(n) shift), custom CircularQueue ring buffer (O(1)), and C-backed collections.deque (O(1)).

## Measurements

| Implementation | Input Size | Iterations | Mean (ms) | Median (ms) | P95 (ms) | Std Dev (ms) | Peak Mem (KB) | Speedup vs Slowest |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| list.pop(0) | 500 | 5 | 0.0790 | 0.0737 | 0.1071 | 0.0252 | 11.77 | 5.36x |
| CircularQueue (Python) | 500 | 5 | 0.4231 | 0.4630 | 0.4843 | 0.0681 | 12.25 | 1.00x |
| collections.deque (C) | 500 | 5 | 0.0792 | 0.0689 | 0.1056 | 0.0198 | 12.52 | 5.34x |
| list.pop(0) | 2,000 | 5 | 0.6817 | 0.7040 | 0.7284 | 0.0573 | 70.34 | 2.64x |
| CircularQueue (Python) | 2,000 | 5 | 1.7983 | 1.7890 | 2.0180 | 0.1752 | 70.82 | 1.00x |
| collections.deque (C) | 2,000 | 5 | 0.3257 | 0.3259 | 0.3774 | 0.0521 | 71.26 | 5.52x |
| list.pop(0) | 5,000 | 5 | 2.7167 | 2.6712 | 2.9769 | 0.1922 | 189.18 | 1.51x |
| CircularQueue (Python) | 5,000 | 5 | 4.0966 | 3.9975 | 4.4668 | 0.3365 | 187.95 | 1.00x |
| collections.deque (C) | 5,000 | 5 | 0.6766 | 0.6799 | 0.7214 | 0.0311 | 189.24 | 6.05x |

## Technical Observations

- At n=5,000, collections.deque (C) was fastest (0.6766 ms mean), 6.05x faster than CircularQueue (Python) (4.0966 ms).
- At moderate n (<=5,000), CPython's C-level memmove in list.pop(0) can still beat pure-Python ring-buffer indexing overhead.

## Visual Comparison

![FIFO Queue Implementations: list vs Ring Buffer vs deque](ds-queue-comparison.png)

## Methodology Notes

- Measured using `time.perf_counter_ns()` after explicit warmup iterations and garbage collection.
- Peak Python heap allocation captured with `tracemalloc` in an isolated run (excludes C-level buffers outside Python allocator).
- All numbers represent real executions in the recorded environment above; no synthetic estimates are used.
