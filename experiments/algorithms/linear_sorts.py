"""Non-comparison linear-time sorting: Counting Sort, LSD Radix Sort, and Bucket Sort."""

from __future__ import annotations

from collections.abc import Sequence

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-021",
    "title": "Linear-Time Sorts (Counting/Radix/Bucket)",
    "category": "algorithms",
    "problem_statement": (
        "Bypass the Omega(n log n) comparison-sort lower bound when keys are bounded integers, "
        "fixed-radix integers, or uniformly distributed floating-point values."
    ),
    "explanation": (
        "Counting sort tallies integer frequencies and writes elements stably using prefix sums. "
        "LSD radix sort chains stable base-256 counting passes from least to most significant "
        "byte. Bucket sort scatters normalized floats into n bins and insertion-sorts each bin."
    ),
    "time_complexity": "counting O(n + k), radix O(d * (n + b)), bucket O(n) expected uniform",
    "space_complexity": "O(n + k) counting; O(n + b) radix and bucket",
    "applications": [
        "Suffix-array and histogram integer sorting",
        "Fixed-width key sorting in database engines",
        "Uniform floating-point coordinate binning",
    ],
    "limitations": [
        "Counting sort wastes memory when key range (max - min) greatly exceeds n.",
        "Bucket sort degrades to O(n^2) if inputs cluster into a single bucket.",
    ],
    "example_input": "ints=[170,45,75,90,802,24,2,66]; floats=[0.42,0.13,0.91,0.27]",
    "example_output": "sorted matches Python builtin sorted()",
}


def counting_sort(values: Sequence[int]) -> list[int]:
    if not values:
        return []
    lo, hi = min(values), max(values)
    span = hi - lo + 1
    counts = [0] * span
    for v in values:
        counts[v - lo] += 1
    for i in range(1, span):
        counts[i] += counts[i - 1]
    out = [0] * len(values)
    for v in reversed(values):
        idx = v - lo
        counts[idx] -= 1
        out[counts[idx]] = v
    return out


def radix_sort(values: Sequence[int], base: int = 256) -> list[int]:
    """Stable LSD radix sort supporting negative integers via offset shift."""
    if not values:
        return []
    lo = min(values)
    arr = [v - lo for v in values]
    max_val = max(arr)
    exp = 1
    n = len(arr)
    while max_val // exp > 0:
        counts = [0] * base
        for v in arr:
            counts[(v // exp) % base] += 1
        for i in range(1, base):
            counts[i] += counts[i - 1]
        out = [0] * n
        for v in reversed(arr):
            digit = (v // exp) % base
            counts[digit] -= 1
            out[counts[digit]] = v
        arr = out
        exp *= base
    return [v + lo for v in arr]


def bucket_sort(values: Sequence[float]) -> list[float]:
    """Bucket sort over arbitrary finite numeric values using min-max normalization."""
    if len(values) <= 1:
        return list(values)
    lo, hi = min(values), max(values)
    if lo == hi:
        return list(values)
    n = len(values)
    buckets: list[list[float]] = [[] for _ in range(n)]
    scale = (n - 1) / (hi - lo)
    for v in values:
        buckets[int((v - lo) * scale)].append(float(v))
    out: list[float] = []
    for bucket in buckets:
        bucket.sort()
        out.extend(bucket)
    return out


def run_experiment() -> dict:
    ints = [170, -12, 45, 75, 90, 802, 24, 2, 66, -3, 0, 45]
    floats = [0.78, 0.17, 0.39, 0.26, 0.72, 0.94, 0.21, 0.12, 0.23, 0.68]
    expected_ints = sorted(ints)
    expected_floats = sorted(floats)
    return build_result(
        task_id="AL-021",
        title=str(EXPERIMENT_META["title"]),
        parameters={"int_count": len(ints), "float_count": len(floats)},
        metrics={
            "counting_matches": counting_sort(ints) == expected_ints,
            "radix_matches": radix_sort(ints) == expected_ints,
            "bucket_matches": bucket_sort(floats) == expected_floats,
        },
        observations=[
            "Reverse-order placement preserved stability in both counting and LSD radix sort.",
            "Min-offset shifting allowed radix sort to handle negative integers without bit tricks.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
