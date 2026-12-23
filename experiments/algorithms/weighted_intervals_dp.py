"""Weighted Interval Scheduling solved optimally with sorting, binary search, and DP."""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Sequence

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-026",
    "title": "Weighted Interval Scheduling DP",
    "category": "algorithms",
    "problem_statement": (
        "Select a non-overlapping subset of (start, end, weight) jobs maximizing total weight "
        "when greedy earliest-finish selection is no longer optimal."
    ),
    "explanation": (
        "Intervals are sorted by finish time. For job i, bisect_right finds the latest "
        "compatible predecessor p(i) ending at or before start[i]. DP chooses max(skip=dp[i-1], "
        "take=weight[i] + dp[p(i)]) and backtracks chosen jobs."
    ),
    "time_complexity": "O(n log n)",
    "space_complexity": "O(n)",
    "applications": [
        "Cloud compute reservation and ad-slot revenue maximization",
        "Non-preemptive weighted task scheduling on a single machine",
        "Timeline event prioritization with value weights",
    ],
    "limitations": [
        "Single-resource model only; multi-machine variants require min-cost flow or MILP.",
        "Assumes half-open compatibility (end <= next_start).",
    ],
    "example_input": "[(1,3,5),(2,5,6),(4,6,5),(6,7,4),(5,8,11),(7,9,2)]",
    "example_output": "max_weight=17.0, chosen=[(2,5,6),(5,8,11)]",
}

Job = tuple[float, float, float]


def weighted_interval_schedule(jobs: Sequence[Job]) -> tuple[float, list[Job]]:
    if not jobs:
        return 0.0, []
    ordered = sorted(jobs, key=lambda j: (j[1], j[0]))
    ends = [j[1] for j in ordered]
    n = len(ordered)
    dp = [0.0] * (n + 1)
    pred = [0] * n

    for i in range(n):
        start, _, weight = ordered[i]
        p = bisect_right(ends, start, 0, i)
        pred[i] = p
        take = weight + dp[p]
        skip = dp[i]
        dp[i + 1] = take if take > skip else skip

    chosen: list[Job] = []
    i = n
    while i > 0:
        start, end, weight = ordered[i - 1]
        p = pred[i - 1]
        if weight + dp[p] >= dp[i - 1]:
            chosen.append((start, end, weight))
            i = p
        else:
            i -= 1
    chosen.reverse()
    return dp[n], chosen


def run_experiment() -> dict:
    jobs: list[Job] = [
        (1, 3, 5),
        (2, 5, 6),
        (4, 6, 5),
        (6, 7, 4),
        (5, 8, 11),
        (7, 9, 2),
    ]
    total, chosen = weighted_interval_schedule(jobs)
    return build_result(
        task_id="AL-026",
        title=str(EXPERIMENT_META["title"]),
        parameters={"job_count": len(jobs)},
        metrics={
            "max_weight": total,
            "chosen_count": len(chosen),
            "chosen_jobs": [list(j) for j in chosen],
        },
        observations=[
            "DP skipped early low-weight job (1,3,5) to capture (2,5,6) + (5,8,11) = 17.0.",
            "Binary search on sorted finish times reduced predecessor lookup to O(log n).",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
