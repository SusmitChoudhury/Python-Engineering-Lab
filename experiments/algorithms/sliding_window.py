"""Fixed and variable sliding-window algorithms for subarray sums and substring coverage."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-008",
    "title": "Fixed & Variable Sliding Window",
    "category": "algorithms",
    "problem_statement": (
        "Compute contiguous subarray maxima, longest unique-character runs, and shortest "
        "covering substrings in linear time without restarting scans at every index."
    ),
    "explanation": (
        "A right pointer expands the window to gather state while a left pointer contracts it "
        "once a capacity or coverage invariant holds. Because neither pointer moves backward, "
        "each element enters and exits the window at most once."
    ),
    "time_complexity": "O(n) for max_sum_fixed_window, longest_unique_substring, min_window",
    "space_complexity": "O(1) fixed sum; O(alphabet) for character frequency maps",
    "applications": [
        "Streaming moving-average and peak throughput windows",
        "Log line span matching for required token sets",
        "Duplicate-free token sequence detection",
    ],
    "limitations": [
        "Shrink-on-violation logic for sum targets requires non-negative values.",
        "Fixed window raises ValueError if window size exceeds sequence length.",
    ],
    "example_input": "s='ADOBECODEBANC', target='ABC'",
    "example_output": "min_window='BANC', longest_unique('abcabcbb')=3",
}


def max_sum_fixed_window(values: Sequence[float], k: int) -> float:
    if k <= 0 or k > len(values):
        raise ValueError("k must satisfy 1 <= k <= len(values)")
    window = float(sum(values[:k]))
    best = window
    for i in range(k, len(values)):
        window += values[i] - values[i - k]
        if window > best:
            best = window
    return best


def longest_unique_substring(text: str) -> int:
    last_seen: dict[str, int] = {}
    left = 0
    best = 0
    for right, ch in enumerate(text):
        prev = last_seen.get(ch)
        if prev is not None and prev >= left:
            left = prev + 1
        last_seen[ch] = right
        best = max(best, right - left + 1)
    return best


def min_window_substring(text: str, required: str) -> str:
    if not required or len(required) > len(text):
        return ""
    need = Counter(required)
    have: dict[str, int] = {}
    required_kinds = len(need)
    formed = 0
    left = 0
    best_len = len(text) + 1
    best_start = 0

    for right, ch in enumerate(text):
        if ch in need:
            have[ch] = have.get(ch, 0) + 1
            if have[ch] == need[ch]:
                formed += 1
        while formed == required_kinds:
            if right - left + 1 < best_len:
                best_len = right - left + 1
                best_start = left
            drop = text[left]
            if drop in need:
                have[drop] -= 1
                if have[drop] < need[drop]:
                    formed -= 1
            left += 1

    return "" if best_len > len(text) else text[best_start : best_start + best_len]


def run_experiment() -> dict:
    nums = [2, 1, 5, 1, 3, 2, 8, -1, 4]
    return build_result(
        task_id="AL-008",
        title=str(EXPERIMENT_META["title"]),
        parameters={"fixed_k": 3, "window_text": "ADOBECODEBANC"},
        metrics={
            "max_window_sum_k3": max_sum_fixed_window(nums, 3),
            "longest_unique_len": longest_unique_substring("abcabcbbdefg"),
            "min_window_abc": min_window_substring("ADOBECODEBANC", "ABC"),
        },
        observations=[
            "Incremental add/subtract kept fixed-window evaluation strictly O(n).",
            "Two-pointer demand tracking contracted directly to the shortest valid substring 'BANC'.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
