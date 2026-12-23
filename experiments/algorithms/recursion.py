"""Recursion, backtracking, divide-and-conquer, and memoized recursion patterns."""

from __future__ import annotations

from functools import lru_cache

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-003",
    "title": "Recursion & Backtracking Patterns",
    "category": "algorithms",
    "problem_statement": (
        "Demonstrate structured recursion with pruning and divide-and-conquer using "
        "N-Queens constraint backtracking, fast exponentiation, and nested JSON flattening."
    ),
    "explanation": (
        "N-Queens tracks occupied columns and both diagonals (row-col, row+col) in O(1) "
        "sets, pruning invalid partial boards early. Binary exponentiation halves the "
        "exponent per recursive step for O(log e) multiplications. Iterative comparison "
        "highlights Python's call-stack limits."
    ),
    "time_complexity": "N-Queens O(N!) heavily pruned; fast_pow O(log e); subsets O(n * 2^n)",
    "space_complexity": "O(N) recursion stack for N-Queens; O(log e) for fast_pow",
    "applications": [
        "Constraint satisfaction & scheduling puzzles",
        "Arbitrary-precision modular exponentiation",
        "Recursive AST/config tree traversal",
    ],
    "limitations": [
        "Python does not optimize tail calls and defaults to a recursion limit near 1,000 frames.",
        "Backtracking explodes exponentially on large unconstrained search spaces.",
    ],
    "example_input": "solve_n_queens(8), fast_pow(3, 19, 1_000_000_007)",
    "example_output": "92 solutions for 8-Queens; 1162261467 mod 1e9+7",
}


def count_n_queens(n: int) -> int:
    if n < 1:
        raise ValueError("n must be >= 1")
    cols: set[int] = set()
    diag1: set[int] = set()
    diag2: set[int] = set()
    solutions = 0

    def _backtrack(row: int) -> None:
        nonlocal solutions
        if row == n:
            solutions += 1
            return
        for col in range(n):
            d1, d2 = row - col, row + col
            if col in cols or d1 in diag1 or d2 in diag2:
                continue
            cols.add(col)
            diag1.add(d1)
            diag2.add(d2)
            _backtrack(row + 1)
            cols.remove(col)
            diag1.remove(d1)
            diag2.remove(d2)

    _backtrack(0)
    return solutions


def fast_pow(base: int, exp: int, mod: int | None = None) -> int:
    if exp < 0:
        raise ValueError("Negative exponents not supported")
    if exp == 0:
        return 1 % mod if mod else 1
    half = fast_pow(base, exp // 2, mod)
    sq = half * half
    if mod:
        sq %= mod
    if exp % 2 == 1:
        res = sq * base
        return res % mod if mod else res
    return sq


def flatten_dict(data: dict, *, sep: str = ".", prefix: str = "") -> dict:
    """Recursively flatten nested dictionaries into dotted keys."""
    out: dict = {}
    for key, value in data.items():
        full_key = f"{prefix}{sep}{key}" if prefix else str(key)
        if isinstance(value, dict) and value:
            out.update(flatten_dict(value, sep=sep, prefix=full_key))
        else:
            out[full_key] = value
    return out


@lru_cache(maxsize=None)
def fibonacci_memo(n: int) -> int:
    if n < 0:
        raise ValueError("n must be non-negative")
    if n <= 1:
        return n
    return fibonacci_memo(n - 1) + fibonacci_memo(n - 2)


def run_experiment() -> dict:
    q8 = count_n_queens(8)
    mod_val = fast_pow(3, 19, 1_000_000_007)
    nested = {"service": {"db": {"host": "localhost", "port": 5432}, "retries": 3}}
    flat = flatten_dict(nested)
    fib40 = fibonacci_memo(40)

    return build_result(
        task_id="AL-003",
        title=EXPERIMENT_META["title"],
        parameters={"n_queens": 8, "pow_base": 3, "pow_exp": 19, "fibonacci_n": 40},
        metrics={
            "n_queens_8_solutions": q8,
            "fast_pow_matches_builtin": mod_val == pow(3, 19, 1_000_000_007),
            "flattened_key_count": len(flat),
            "fibonacci_40": fib40,
        },
        observations=[
            "Diagonal hash sets pruned invalid 8-Queens placements in O(1) time per column check.",
            "Memoization collapsed Fibonacci(40) recursion from exponential calls to 41 unique subproblems.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
