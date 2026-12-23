"""Matrix Chain Multiplication DP determining minimum scalar operations and parenthesization."""

from __future__ import annotations

from collections.abc import Sequence

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-023",
    "title": "Matrix Chain Multiplication DP",
    "category": "algorithms",
    "problem_statement": (
        "Choose an associative parenthesization for a chain of matrix multiplications that "
        "minimizes total scalar multiplications."
    ),
    "explanation": (
        "Interval DP fills dp[i][j] for increasing chain lengths L = 2..n by testing every "
        "split point k in [i, j - 1]: dp[i][k] + dp[k + 1][j] + p[i] * p[k + 1] * p[j + 1]. "
        "A split table reconstructs the optimal parenthesized expression."
    ),
    "time_complexity": "O(n^3)",
    "space_complexity": "O(n^2)",
    "applications": [
        "Compiler and tensor-graph contraction ordering (einsum optimization)",
        "Relational join-order cost estimation",
        "Polygon triangulation interval DP template",
    ],
    "limitations": [
        "Cubic DP becomes costly for very long chains without approximation heuristics.",
        "Assumes dense standard matrix multiply cost p*q*r.",
    ],
    "example_input": "dims=[30, 35, 15, 5, 10, 20, 25]",
    "example_output": "min_ops=15125, order='((A1(A2A3))((A4A5)A6))'",
}


def matrix_chain_order(dims: Sequence[int]) -> tuple[int, str]:
    """Return (min_scalar_ops, parenthesization) for matrices dims[i] x dims[i+1]."""
    n = len(dims) - 1
    if n <= 0:
        raise ValueError("dims must contain at least 2 entries")
    if n == 1:
        return 0, "A1"

    dp = [[0] * n for _ in range(n)]
    split = [[0] * n for _ in range(n)]

    for length in range(2, n + 1):
        for i in range(n - length + 1):
            j = i + length - 1
            best = 10**18
            best_k = i
            for k in range(i, j):
                cost = dp[i][k] + dp[k + 1][j] + dims[i] * dims[k + 1] * dims[j + 1]
                if cost < best:
                    best = cost
                    best_k = k
            dp[i][j] = best
            split[i][j] = best_k

    def _fmt(i: int, j: int) -> str:
        if i == j:
            return f"A{i + 1}"
        k = split[i][j]
        return f"({_fmt(i, k)}{_fmt(k + 1, j)})"

    return dp[0][n - 1], _fmt(0, n - 1)


def run_experiment() -> dict:
    dims = [30, 35, 15, 5, 10, 20, 25]
    min_ops, expr = matrix_chain_order(dims)
    left_to_right = sum(dims[0] * dims[k] * dims[k + 1] for k in range(1, len(dims) - 1))
    return build_result(
        task_id="AL-023",
        title=str(EXPERIMENT_META["title"]),
        parameters={"dims": dims, "matrix_count": len(dims) - 1},
        metrics={
            "min_scalar_ops": min_ops,
            "left_to_right_ops": left_to_right,
            "speedup_factor": round(left_to_right / min_ops, 2),
            "parenthesization": expr,
        },
        observations=[
            "Optimal parenthesization eliminated a large fraction of scalar multiplies vs naive order.",
            "Split-index memoization reconstructed the exact binary association tree.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
