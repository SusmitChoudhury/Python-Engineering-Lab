# Benchmark Report: Classifier Fit + Predict Latency (Pure NumPy Models)

- **Benchmark ID:** `ml-classifier-latency`
- **Category:** `ml_engineering`
- **Executed At (UTC):** `2026-12-23T06:49:16.117703+00:00`
- **Environment:** Python `3.13.7` · NumPy `2.3.4` · Pandas `2.3.3` · Windows-11-10.0.26300-SP0 (16 CPUs)

## Objective

Measures combined training and holdout inference wall time and peak Python heap memory across Logistic Regression, Gaussian Naive Bayes, and vectorized k-NN on 1,200 samples.

## Measurements

| Implementation | Input Size | Iterations | Mean (ms) | Median (ms) | P95 (ms) | Std Dev (ms) | Peak Mem (KB) | Speedup vs Slowest |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Logistic Regression (GD) | 1,200 | 7 | 26.7614 | 28.6422 | 33.0001 | 4.8548 | 46.36 | 1.45x |
| Gaussian Naive Bayes | 1,200 | 7 | 0.5800 | 0.5984 | 0.8558 | 0.1664 | 44.74 | 67.03x |
| k-NN (k=7 vectorized) | 1,200 | 7 | 38.8785 | 38.6166 | 44.6558 | 3.2083 | 21130.23 | 1.00x |

## Technical Observations

- Gaussian Naive Bayes requires a single closed-form pass for class means and variances.
- Vectorized k-NN shifts memory cost to the pairwise (m x n x d) distance tensor during prediction.

## Visual Comparison

![Classifier Fit + Predict Latency (Pure NumPy Models)](ml-classifier-latency.png)

## Methodology Notes

- Measured using `time.perf_counter_ns()` after explicit warmup iterations and garbage collection.
- Peak Python heap allocation captured with `tracemalloc` in an isolated run (excludes C-level buffers outside Python allocator).
- All numbers represent real executions in the recorded environment above; no synthetic estimates are used.
