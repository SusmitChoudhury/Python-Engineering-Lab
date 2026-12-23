# Benchmark Report: Grouped Aggregation: Pure Python vs Pandas vs NumPy

- **Benchmark ID:** `data-groupby-comparison`
- **Category:** `data_engineering`
- **Executed At (UTC):** `2026-12-23T06:49:09.365816+00:00`
- **Environment:** Python `3.13.7` · NumPy `2.3.4` · Pandas `2.3.3` · Windows-11-10.0.26300-SP0 (16 CPUs)

## Objective

Compares computing per-service mean latency across 5,000 to 50,000 synthetic event records using Python dicts, Pandas groupby, and NumPy bincount.

## Measurements

| Implementation | Input Size | Iterations | Mean (ms) | Median (ms) | P95 (ms) | Std Dev (ms) | Peak Mem (KB) | Speedup vs Slowest |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pure Python dict loop | 5,000 | 5 | 2.0410 | 2.0532 | 2.4987 | 0.4054 | 1.00 | 1.00x |
| Pandas groupby().mean() | 5,000 | 5 | 1.4301 | 1.3786 | 1.8290 | 0.2657 | 212.90 | 1.43x |
| NumPy bincount vectorized | 5,000 | 5 | 0.9598 | 0.9507 | 1.0350 | 0.0473 | 436.66 | 2.13x |
| Pure Python dict loop | 20,000 | 5 | 7.7497 | 7.3260 | 10.2217 | 1.5411 | 1.00 | 1.00x |
| Pandas groupby().mean() | 20,000 | 5 | 2.4870 | 2.2771 | 3.3170 | 0.6049 | 834.11 | 3.12x |
| NumPy bincount vectorized | 20,000 | 5 | 3.7830 | 3.4511 | 5.1381 | 0.7740 | 1740.37 | 2.05x |
| Pure Python dict loop | 50,000 | 5 | 28.0739 | 29.0185 | 29.2502 | 1.5635 | 1.00 | 1.00x |
| Pandas groupby().mean() | 50,000 | 5 | 4.9965 | 4.9031 | 6.2891 | 1.0584 | 1818.74 | 5.62x |
| NumPy bincount vectorized | 50,000 | 5 | 10.7085 | 10.5453 | 11.5096 | 0.7013 | 4347.79 | 2.62x |

## Technical Observations

- At n=50,000, Pandas groupby().mean() recorded the lowest mean latency (4.9965 ms).
- Lowest peak Python traced heap at n=50,000 belonged to Pure Python dict loop (1.00 KB; excludes external C buffers).

## Visual Comparison

![Grouped Aggregation: Pure Python vs Pandas vs NumPy](data-groupby-comparison.png)

## Methodology Notes

- Measured using `time.perf_counter_ns()` after explicit warmup iterations and garbage collection.
- Peak Python heap allocation captured with `tracemalloc` in an isolated run (excludes C-level buffers outside Python allocator).
- All numbers represent real executions in the recorded environment above; no synthetic estimates are used.
