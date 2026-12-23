"""Parametric binary search on the answer for monotonic feasibility optimization problems."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-030",
    "title": "Binary Search on Answer",
    "category": "algorithms",
    "problem_statement": (
        "Minimize a threshold capacity, rate, or maximum partition load whenever feasibility "
        "is monotonic over the integer answer domain."
    ),
    "explanation": (
        "If feasible(x) is False below the optimum and True at or above it, generic lower-bound "
        "binary search over [lo, hi] locates the smallest valid answer in O(log(hi - lo)) "
        "feasibility evaluations. Demonstrated with array load splitting and shipping capacity."
    ),
    "time_complexity": "O(n log(sum(weights)))",
    "space_complexity": "O(1) auxiliary",
    "applications": [
        "Load-balancing partition ceiling minimization",
        "Batch shipping and bandwidth provisioning",
        "SLA rate-limit and timeout threshold tuning",
    ],
    "limitations": [
        "Strictly requires monotonicity of the feasibility predicate.",
        "Bounds [lo, hi] must bracket a feasible solution.",
    ],
    "example_input": "weights=[7,2,5,10,8], max_partitions=2",
    "example_output": "min_largest_sum=18",
}


def binary_search_min_feasible(
    lo: int,
    hi: int,
    is_feasible: Callable[[int], bool],
) -> int:
    if lo > hi:
        raise ValueError("lo must be <= hi")
    while lo < hi:
        mid = lo + (hi - lo) // 2
        if is_feasible(mid):
            hi = mid
        else:
            lo = mid + 1
    if not is_feasible(lo):
        raise ValueError("no feasible value exists in [lo, hi]")
    return lo


def split_array_min_max_sum(nums: Sequence[int], k: int) -> int:
    """Split non-negative nums into at most k contiguous groups minimizing max group sum."""
    if not nums or k <= 0 or k > len(nums):
        raise ValueError("require non-empty nums and 1 <= k <= len(nums)")

    def can_split(limit: int) -> bool:
        groups = 1
        curr = 0
        for x in nums:
            if curr + x > limit:
                groups += 1
                curr = x
                if groups > k:
                    return False
            else:
                curr += x
        return True

    return binary_search_min_feasible(max(nums), sum(nums), can_split)


def min_shipping_capacity(weights: Sequence[int], days: int) -> int:
    """Find minimum daily vessel capacity to ship packages in order within given days."""
    return split_array_min_max_sum(weights, min(days, len(weights)))


def run_experiment() -> dict:
    nums = [7, 2, 5, 10, 8]
    packages = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    best_split = split_array_min_max_sum(nums, 2)
    ship_cap = min_shipping_capacity(packages, 5)
    return build_result(
        task_id="AL-030",
        title=str(EXPERIMENT_META["title"]),
        parameters={"nums": nums, "k": 2, "shipping_days": 5},
        metrics={"split_min_max_sum": best_split, "min_ship_capacity_5d": ship_cap},
        observations=[
            "Greedy feasibility check ran in O(n) per binary-search probe.",
            "Lower bound max(nums) and upper bound sum(nums) tightly bracketed the optimum.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
