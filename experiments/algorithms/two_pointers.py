"""Two-pointer solvers for sorted pair sum, unique triplets, and trapped rainwater."""

from __future__ import annotations

from collections.abc import Sequence

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-007",
    "title": "Two-Pointer Technique Suite",
    "category": "algorithms",
    "problem_statement": (
        "Eliminate nested loops on monotonic array problems such as pair sum, zero-sum "
        "triplets, and trapping rainwater between elevation bars."
    ),
    "explanation": (
        "Opposite-end pointers monotonically shrink the feasible search region using sorted "
        "order or boundary heights. Because each pointer advances at most n times, pair sum "
        "and rainwater finish in O(n) while deduplicated three-sum finishes in O(n^2)."
    ),
    "time_complexity": "two_sum_sorted O(n), trap_rainwater O(n), three_sum_zero O(n^2)",
    "space_complexity": "O(1) auxiliary for pair sum and rainwater; O(n) sort copy for three_sum",
    "applications": [
        "Linear-time joins and merge steps on sorted indexes",
        "Combinatorial target-sum filtering",
        "Elevation profile capacity computation",
    ],
    "limitations": [
        "Pair sum requires pre-sorted input.",
        "Three-sum sorts a copy, incurring O(n log n) before the O(n^2) sweep.",
    ],
    "example_input": "heights=[0,1,0,2,1,0,1,3,2,1,2,1]",
    "example_output": "trapped_water=6, pair_found=(1, 4)",
}


def two_sum_sorted(nums: Sequence[int], target: int) -> tuple[int, int] | None:
    lo, hi = 0, len(nums) - 1
    while lo < hi:
        total = nums[lo] + nums[hi]
        if total == target:
            return lo, hi
        if total < target:
            lo += 1
        else:
            hi -= 1
    return None


def three_sum_zero(nums: Sequence[int]) -> list[tuple[int, int, int]]:
    arr = sorted(nums)
    n = len(arr)
    out: list[tuple[int, int, int]] = []
    for i in range(n - 2):
        if i > 0 and arr[i] == arr[i - 1]:
            continue
        if arr[i] > 0:
            break
        lo, hi = i + 1, n - 1
        while lo < hi:
            total = arr[i] + arr[lo] + arr[hi]
            if total == 0:
                out.append((arr[i], arr[lo], arr[hi]))
                lo += 1
                hi -= 1
                while lo < hi and arr[lo] == arr[lo - 1]:
                    lo += 1
                while lo < hi and arr[hi] == arr[hi + 1]:
                    hi -= 1
            elif total < 0:
                lo += 1
            else:
                hi -= 1
    return out


def trap_rainwater(heights: Sequence[int]) -> int:
    if len(heights) < 3:
        return 0
    lo, hi = 0, len(heights) - 1
    left_max, right_max = 0, 0
    water = 0
    while lo < hi:
        if heights[lo] < heights[hi]:
            if heights[lo] >= left_max:
                left_max = heights[lo]
            else:
                water += left_max - heights[lo]
            lo += 1
        else:
            if heights[hi] >= right_max:
                right_max = heights[hi]
            else:
                water += right_max - heights[hi]
            hi -= 1
    return water


def run_experiment() -> dict:
    sorted_vals = [1, 3, 5, 7, 11, 14, 19]
    pair = two_sum_sorted(sorted_vals, 18)
    triplets = three_sum_zero([-1, 0, 1, 2, -1, -4])
    water = trap_rainwater([0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1])
    return build_result(
        task_id="AL-007",
        title=str(EXPERIMENT_META["title"]),
        parameters={"target_pair_sum": 18, "rain_bars": 12},
        metrics={
            "pair_indices": list(pair) if pair else None,
            "zero_triplets": [list(t) for t in triplets],
            "trapped_water": water,
        },
        observations=[
            "Opposite-end pointers resolved sorted pair sum and trapped water in O(1) extra space.",
            "Duplicate skipping in three_sum_zero emitted only unique triplets.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
