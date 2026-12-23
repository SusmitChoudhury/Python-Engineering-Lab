"""Kadane's algorithm for linear and circular maximum-sum contiguous subarrays."""

from __future__ import annotations

from collections.abc import Sequence

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-009",
    "title": "Kadane Maximum Subarray & Circular",
    "category": "algorithms",
    "problem_statement": (
        "Identify the contiguous slice maximizing total sum in both linear and wrap-around "
        "circular numeric arrays in a single pass."
    ),
    "explanation": (
        "At each index, the best ending subarray either extends the previous best or restarts "
        "at the current value. For circular arrays, a wrap-around subarray is the complement of "
        "the minimum contiguous subarray, so the answer is max(max_kadane, total - min_kadane) "
        "unless every element is negative."
    ),
    "time_complexity": "O(n) single pass",
    "space_complexity": "O(1)",
    "applications": [
        "Maximum profit interval detection in returns series",
        "1D signal burst and anomaly energy detection",
        "Cyclic buffer peak load windowing",
    ],
    "limitations": [
        "Returns a single optimal interval when multiple slices tie.",
        "Empty input raises ValueError because no non-empty subarray exists.",
    ],
    "example_input": "linear=[-2,1,-3,4,-1,2,1,-5,4]; circular=[5,-3,5]",
    "example_output": "linear_sum=6 [3:7], circular_sum=10",
}


def kadane_max_subarray(values: Sequence[float]) -> tuple[float, int, int]:
    """Return (max_sum, start, end_exclusive) for the best non-empty subarray."""
    if not values:
        raise ValueError("values must be non-empty")
    best_sum = float(values[0])
    best_lo, best_hi = 0, 1
    curr_sum = float(values[0])
    curr_lo = 0
    for i in range(1, len(values)):
        val = float(values[i])
        if val > curr_sum + val:
            curr_sum = val
            curr_lo = i
        else:
            curr_sum += val
        if curr_sum > best_sum:
            best_sum = curr_sum
            best_lo = curr_lo
            best_hi = i + 1
    return best_sum, best_lo, best_hi


def kadane_circular_max(values: Sequence[float]) -> float:
    """Return maximum non-empty subarray sum allowing wrap-around."""
    if not values:
        raise ValueError("values must be non-empty")
    total = float(values[0])
    curr_max = max_sum = float(values[0])
    curr_min = min_sum = float(values[0])
    for i in range(1, len(values)):
        val = float(values[i])
        total += val
        curr_max = max(val, curr_max + val)
        max_sum = max(max_sum, curr_max)
        curr_min = min(val, curr_min + val)
        min_sum = min(min_sum, curr_min)
    if max_sum < 0:
        return max_sum
    return max(max_sum, total - min_sum)


def run_experiment() -> dict:
    linear = [-2, 1, -3, 4, -1, 2, 1, -5, 4]
    circular = [5, -3, 5]
    all_neg = [-8, -3, -6, -2]
    best, start, end = kadane_max_subarray(linear)
    return build_result(
        task_id="AL-009",
        title=str(EXPERIMENT_META["title"]),
        parameters={"linear_len": len(linear), "circular": circular},
        metrics={
            "linear_max_sum": best,
            "linear_slice": [start, end],
            "circular_max_sum": kadane_circular_max(circular),
            "all_negative_circular": kadane_circular_max(all_neg),
        },
        observations=[
            "Guarding max_sum < 0 prevented the all-negative circular case from returning 0.",
            "Tracking restart indices recovered the exact slice [4, -1, 2, 1].",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
