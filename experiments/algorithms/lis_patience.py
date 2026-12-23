"""O(n log n) Longest Increasing Subsequence (LIS) via patience sorting with reconstruction."""

from __future__ import annotations

import itertools
from bisect import bisect_left
from collections.abc import Sequence

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-024",
    "title": "O(n log n) LIS Patience Sorting",
    "category": "algorithms",
    "problem_statement": (
        "Compute both the length and an actual strictly increasing subsequence in O(n log n) "
        "time instead of the classic O(n^2) DP scan."
    ),
    "explanation": (
        "Patience sorting maintains tails[k] as the smallest ending value of any increasing "
        "subsequence of length k + 1, paired with its original index. Binary search places each "
        "element via bisect_left while parent pointers reconstruct one valid optimal sequence."
    ),
    "time_complexity": "O(n log n)",
    "space_complexity": "O(n)",
    "applications": [
        "Diff and LCS reduction on unique-line sequences",
        "Version sequence monotonicity and regression analysis",
        "Box-stacking and envelope nesting optimizations",
    ],
    "limitations": [
        "Reconstructs one valid optimal subsequence rather than enumerating all ties.",
        "Use bisect_right if non-decreasing subsequences are desired.",
    ],
    "example_input": "values=[10, 9, 2, 5, 3, 7, 101, 18]",
    "example_output": "length=4, subsequence=[2, 3, 7, 18]",
}


def longest_increasing_subsequence(values: Sequence[float]) -> list[float]:
    if not values:
        return []
    tails: list[float] = []
    tail_idx: list[int] = []
    prev = [-1] * len(values)

    for i, val in enumerate(values):
        pos = bisect_left(tails, val)
        if pos == len(tails):
            tails.append(val)
            tail_idx.append(i)
        else:
            tails[pos] = val
            tail_idx[pos] = i
        if pos > 0:
            prev[i] = tail_idx[pos - 1]

    seq: list[float] = []
    idx = tail_idx[-1]
    while idx != -1:
        seq.append(values[idx])
        idx = prev[idx]
    seq.reverse()
    return seq


def lis_length(values: Sequence[float]) -> int:
    tails: list[float] = []
    for val in values:
        pos = bisect_left(tails, val)
        if pos == len(tails):
            tails.append(val)
        else:
            tails[pos] = val
    return len(tails)


def run_experiment() -> dict:
    values = [10, 9, 2, 5, 3, 7, 101, 18, 20, 4, 25]
    subseq = longest_increasing_subsequence(values)
    strictly_inc = all(a < b for a, b in itertools.pairwise(subseq))
    return build_result(
        task_id="AL-024",
        title=str(EXPERIMENT_META["title"]),
        parameters={"sequence_len": len(values)},
        metrics={
            "lis_length": len(subseq),
            "subsequence": subseq,
            "strictly_increasing": strictly_inc,
        },
        observations=[
            "Maintaining smallest tails preserved binary-search monotonicity in O(n log n).",
            "Parent index pointers reconstructed a genuine subsequence rather than the tails buffer.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
