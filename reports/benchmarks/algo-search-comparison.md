# Benchmark Report: Searching Algorithms: Linear vs Jump vs Exponential vs Binary

- **Benchmark ID:** `algo-search-comparison`
- **Category:** `algorithms`
- **Executed At (UTC):** `2026-12-23T08:00:17.514734+00:00`
- **Environment:** Python `3.12.16` · NumPy `2.5.5` · Pandas `2.3.3` · Linux-7.0.0-1024-azure-x86_64-with-glibc2.43 (4 CPUs)

## Objective

Compares four search implementations querying four targets across sorted integer arrays ranging from 10,000 to 150,000 elements.

## Measurements

| Implementation | Input Size | Iterations | Mean (ms) | Median (ms) | P95 (ms) | Std Dev (ms) | Peak Mem (KB) | Speedup vs Slowest |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Linear Search | 10,000 | 5 | 1.0886 | 1.0239 | 1.4942 | 0.2673 | 0.73 | 1.00x |
| Jump Search | 10,000 | 5 | 0.0932 | 0.0910 | 0.0987 | 0.0037 | 0.74 | 11.68x |
| Exponential Search | 10,000 | 5 | 0.0168 | 0.0149 | 0.0251 | 0.0047 | 0.78 | 64.80x |
| Binary Search | 10,000 | 5 | 0.0139 | 0.0118 | 0.0230 | 0.0051 | 0.66 | 78.32x |
| Linear Search | 50,000 | 5 | 3.8480 | 3.6920 | 4.4446 | 0.3338 | 0.73 | 1.00x |
| Jump Search | 50,000 | 5 | 0.2381 | 0.2346 | 0.2619 | 0.0142 | 0.75 | 16.16x |
| Exponential Search | 50,000 | 5 | 0.0255 | 0.0184 | 0.0404 | 0.0112 | 0.78 | 150.90x |
| Binary Search | 50,000 | 5 | 0.0172 | 0.0143 | 0.0291 | 0.0068 | 0.66 | 223.72x |
| Linear Search | 150,000 | 5 | 11.3221 | 11.0955 | 12.2824 | 0.5374 | 0.73 | 1.00x |
| Jump Search | 150,000 | 5 | 0.3672 | 0.3955 | 0.4148 | 0.0508 | 0.80 | 30.83x |
| Exponential Search | 150,000 | 5 | 0.0232 | 0.0195 | 0.0373 | 0.0079 | 0.78 | 488.02x |
| Binary Search | 150,000 | 5 | 0.0191 | 0.0160 | 0.0323 | 0.0074 | 0.66 | 592.78x |

## Technical Observations

- Binary and exponential searches remain sub-millisecond even at 150,000 sorted elements.
- Linear search scales linearly with input size and dominates total runtime at n=150,000.

## Visual Comparison

![Searching Algorithms: Linear vs Jump vs Exponential vs Binary](algo-search-comparison.png)

## Methodology Notes

- Measured using `time.perf_counter_ns()` after explicit warmup iterations and garbage collection.
- Peak Python heap allocation captured with `tracemalloc` in an isolated run (excludes C-level buffers outside Python allocator).
- All numbers represent real executions in the recorded environment above; no synthetic estimates are used.
