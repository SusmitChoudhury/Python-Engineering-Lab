# Benchmark Report: Object Layout: __dict__ vs __slots__ Allocation & Memory

- **Benchmark ID:** `internals-slots-memory`
- **Category:** `python_internals`
- **Executed At (UTC):** `2026-12-23T06:49:56.134126+00:00`
- **Environment:** Python `3.13.7` · NumPy `2.3.4` · Pandas `2.3.3` · Windows-11-10.0.26300-SP0 (16 CPUs)

## Objective

Measures allocation latency and peak tracemalloc heap memory for 10k–60k three-attribute records with standard __dict__ versus fixed __slots__.

## Measurements

| Implementation | Input Size | Iterations | Mean (ms) | Median (ms) | P95 (ms) | Std Dev (ms) | Peak Mem (KB) | Speedup vs Slowest |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Regular class (__dict__) | 10,000 | 5 | 5.5462 | 5.2826 | 6.6324 | 0.6589 | 1934.21 | 1.35x |
| Slotted class (__slots__) | 10,000 | 5 | 7.4899 | 7.0661 | 9.0237 | 1.1124 | 1543.65 | 1.00x |
| Regular class (__dict__) | 30,000 | 5 | 21.0008 | 20.1430 | 23.9225 | 2.6472 | 5841.74 | 1.04x |
| Slotted class (__slots__) | 30,000 | 5 | 21.8360 | 20.4116 | 24.2845 | 2.0973 | 4669.93 | 1.00x |
| Regular class (__dict__) | 60,000 | 5 | 52.3908 | 39.3994 | 104.6987 | 29.3728 | 11714.27 | 1.21x |
| Slotted class (__slots__) | 60,000 | 5 | 63.2660 | 51.4482 | 122.6789 | 33.5117 | 9370.59 | 1.00x |

## Technical Observations

- At n=60,000, __slots__ reduced peak traced heap by 20.0% (11714.3 KB vs 9370.6 KB).
- On this Python build, Regular class (__dict__) achieved the lower mean allocation latency (52.39 ms vs 63.27 ms).

## Visual Comparison

![Object Layout: __dict__ vs __slots__ Allocation & Memory](internals-slots-memory.png)

## Methodology Notes

- Measured using `time.perf_counter_ns()` after explicit warmup iterations and garbage collection.
- Peak Python heap allocation captured with `tracemalloc` in an isolated run (excludes C-level buffers outside Python allocator).
- All numbers represent real executions in the recorded environment above; no synthetic estimates are used.
