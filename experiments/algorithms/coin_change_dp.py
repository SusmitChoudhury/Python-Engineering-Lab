"""Coin change (min coins, combination count) and unbounded knapsack dynamic programming."""

from __future__ import annotations

from collections.abc import Sequence

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-022",
    "title": "Coin Change & Unbounded Knapsack DP",
    "category": "algorithms",
    "problem_statement": (
        "Compute the minimum number of coins, total distinct combinations for an amount, and "
        "maximum value under unlimited item reuse where greedy heuristics fail."
    ),
    "explanation": (
        "Bottom-up 1D DP iterates forward over amounts to model unlimited supply. Iterating "
        "coins in the outer loop counts unordered combinations rather than permutations, while "
        "tracking parent coins reconstructs an optimal change breakdown."
    ),
    "time_complexity": "O(amount * len(coins)) and O(capacity * len(items))",
    "space_complexity": "O(amount) / O(capacity)",
    "applications": [
        "Currency dispensing for non-canonical coin denominations",
        "Cutting-stock and packaging fill optimization",
        "Capacity-bounded resource replication planning",
    ],
    "limitations": [
        "Pseudo-polynomial: runtime scales linearly with numeric target amount/capacity.",
        "Assumes positive integer coin denominations and item weights.",
    ],
    "example_input": "coins=[1, 3, 4], amount=6",
    "example_output": "min_coins=2 ([3, 3]), ways=4",
}


def min_coins(coins: Sequence[int], amount: int) -> tuple[int, list[int]]:
    """Return (count, chosen_coins) or (-1, []) if unreachable."""
    if amount < 0:
        raise ValueError("amount must be non-negative")
    sentinel = amount + 1
    dp = [sentinel] * (amount + 1)
    choice = [-1] * (amount + 1)
    dp[0] = 0
    for c in coins:
        if c <= 0:
            raise ValueError("coin denominations must be positive")
        for a in range(c, amount + 1):
            if dp[a - c] + 1 < dp[a]:
                dp[a] = dp[a - c] + 1
                choice[a] = c
    if dp[amount] == sentinel:
        return -1, []
    used: list[int] = []
    curr = amount
    while curr > 0:
        c = choice[curr]
        used.append(c)
        curr -= c
    return dp[amount], sorted(used)


def count_coin_combinations(coins: Sequence[int], amount: int) -> int:
    if amount < 0:
        raise ValueError("amount must be non-negative")
    dp = [0] * (amount + 1)
    dp[0] = 1
    for c in coins:
        if c <= 0:
            raise ValueError("coin denominations must be positive")
        for a in range(c, amount + 1):
            dp[a] += dp[a - c]
    return dp[amount]


def unbounded_knapsack(weights: Sequence[int], values: Sequence[int], capacity: int) -> int:
    if len(weights) != len(values):
        raise ValueError("weights and values must have equal length")
    if capacity < 0:
        raise ValueError("capacity must be non-negative")
    dp = [0] * (capacity + 1)
    for w, v in zip(weights, values, strict=True):
        if w <= 0:
            raise ValueError("item weights must be positive")
        for cap in range(w, capacity + 1):
            cand = dp[cap - w] + v
            if cand > dp[cap]:
                dp[cap] = cand
    return dp[capacity]


def run_experiment() -> dict:
    count, used = min_coins([1, 3, 4], 6)
    ways = count_coin_combinations([1, 2, 5], 5)
    best_val = unbounded_knapsack([2, 3, 5], [10, 14, 30], capacity=11)
    return build_result(
        task_id="AL-022",
        title=str(EXPERIMENT_META["title"]),
        parameters={"coins_non_canonical": [1, 3, 4], "amount": 6, "capacity": 11},
        metrics={
            "min_coins_count": count,
            "min_coins_used": used,
            "ways_make_5": ways,
            "unbounded_knapsack_value": best_val,
        },
        observations=[
            "DP chose [3, 3] (2 coins) where greedy picks [4, 1, 1] (3 coins).",
            "Coin-outer loop ordering counted unordered combinations without permutation duplicates.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
