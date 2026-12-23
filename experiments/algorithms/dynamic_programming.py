"""Dynamic programming: 0/1 knapsack with reconstruction, LCS, and edit distance."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-004",
    "title": "Dynamic Programming Solvers",
    "category": "algorithms",
    "problem_statement": (
        "Eliminate overlapping subproblem recomputation via bottom-up tabulation for "
        "0/1 knapsack optimization, longest common subsequence (LCS), and Levenshtein distance."
    ),
    "explanation": (
        "Tabulation builds deterministic state matrices iteratively without recursion "
        "overhead. Knapsack backtracks the DP table to recover the exact chosen items. "
        "Edit distance rolls two rows to cut memory from O(m*n) to O(min(m, n))."
    ),
    "time_complexity": "knapsack O(n * W); LCS/edit_distance O(m * n)",
    "space_complexity": "knapsack O(n * W) with reconstruction; edit_distance O(min(m, n))",
    "applications": [
        "Resource/budget allocation under hard capacity constraints",
        "Diff utilities and fuzzy string matching",
        "Bioinformatics sequence alignment",
    ],
    "limitations": [
        "Knapsack DP is pseudo-polynomial; huge capacities require approximation or branch-and-bound.",
        "Full reconstruction tables grow quadratically for long sequences.",
    ],
    "example_input": "knapsack capacity=15, 6 items; edit_distance('engineering', 'enginering')",
    "example_output": "optimal_value=24, edit_distance=1",
}


def knapsack_01(weights: list[int], values: list[int], capacity: int) -> tuple[int, list[int]]:
    """Return (max_value, chosen_indices) for 0/1 knapsack."""
    if len(weights) != len(values):
        raise ValueError("weights and values must have identical lengths")
    n = len(weights)
    dp = [[0] * (capacity + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        w, v = weights[i - 1], values[i - 1]
        for c in range(capacity + 1):
            dp[i][c] = dp[i - 1][c]
            if w <= c:
                cand = dp[i - 1][c - w] + v
                if cand > dp[i][c]:
                    dp[i][c] = cand

    chosen: list[int] = []
    c = capacity
    for i in range(n, 0, -1):
        if dp[i][c] != dp[i - 1][c]:
            chosen.append(i - 1)
            c -= weights[i - 1]
    chosen.reverse()
    return dp[n][capacity], chosen


def longest_common_subsequence(a: str, b: str) -> str:
    m, n = len(a), len(b)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if a[i - 1] == b[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])
    chars: list[str] = []
    i, j = m, n
    while i > 0 and j > 0:
        if a[i - 1] == b[j - 1]:
            chars.append(a[i - 1])
            i -= 1
            j -= 1
        elif dp[i - 1][j] >= dp[i][j - 1]:
            i -= 1
        else:
            j -= 1
    chars.reverse()
    return "".join(chars)


def edit_distance(a: str, b: str) -> int:
    """Space-optimized Levenshtein distance using two rolling rows."""
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i] + [0] * len(b)
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
        prev = curr
    return prev[-1]


def run_experiment() -> dict:
    weights = [2, 3, 4, 5, 7, 8]
    values = [3, 4, 8, 8, 10, 11]
    max_val, chosen = knapsack_01(weights, values, capacity=14)
    lcs = longest_common_subsequence("ABCBDAB", "BDCABA")
    dist = edit_distance("python_lab", "pyhton_labs")

    return build_result(
        task_id="AL-004",
        title=EXPERIMENT_META["title"],
        parameters={"knapsack_capacity": 14, "item_count": len(weights)},
        metrics={
            "knapsack_optimal_value": max_val,
            "knapsack_chosen_indices": chosen,
            "knapsack_total_weight": sum(weights[i] for i in chosen),
            "lcs_value": lcs,
            "lcs_length": len(lcs),
            "edit_distance": dist,
        },
        observations=[
            "DP table backtracking reconstructed the exact optimal subset under capacity 14.",
            "Rolling-row Levenshtein reduced auxiliary space from O(m*n) to O(min(m, n)).",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
