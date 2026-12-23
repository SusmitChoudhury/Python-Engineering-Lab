"""AST-based Halstead software complexity metrics (volume, difficulty, effort)."""

from __future__ import annotations

import ast
import math
from collections import Counter

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-011",
    "title": "Halstead Metrics",
    "category": "testing_quality",
    "problem_statement": (
        "Compute Halstead operator/operand counts and derived vocabulary, length, volume, "
        "difficulty, effort, and estimated bugs from Python AST nodes."
    ),
    "explanation": (
        "Halstead metrics quantify program size and cognitive load from distinct and total "
        "counts of operators (n1, N1) and operands (n2, N2). Volume V = N * log2(n) estimates "
        "mental comparisons; difficulty D = (n1/2) * (N2/n2) captures error-proneness."
    ),
    "time_complexity": "O(N) in AST nodes",
    "space_complexity": "O(n1 + n2) for frequency counters",
    "applications": [
        "Estimating review effort across candidate modules",
        "Complementing cyclomatic complexity for data-heavy functions",
        "Computing maintainability index components offline",
    ],
    "limitations": [
        "AST-level operator definitions vary across tooling implementations.",
        "Does not account for external library complexity behind single calls.",
    ],
    "example_input": "Binary search Python source snippet",
    "example_output": "Halstead n1, n2, N1, N2, volume, difficulty, effort, bugs",
}


def compute_halstead(source: str) -> dict[str, float | int]:
    """Compute Halstead metrics from Python source via AST classification."""
    tree = ast.parse(source)
    operators: Counter[str] = Counter()
    operands: Counter[str] = Counter()
    for node in ast.walk(tree):
        if isinstance(node, (ast.BinOp, ast.UnaryOp, ast.BoolOp)):
            operators[type(node.op).__name__] += 1
        elif isinstance(node, ast.Compare):
            for op in node.ops:
                operators[type(op).__name__] += 1
        elif isinstance(node, (ast.Assign, ast.AugAssign, ast.Return, ast.If, ast.For, ast.While, ast.Call)):
            operators[type(node).__name__] += 1
        elif isinstance(node, ast.Name):
            operands[node.id] += 1
        elif isinstance(node, ast.Constant):
            operands[repr(node.value)] += 1

    n1 = len(operators)
    n2 = len(operands)
    total_n1 = sum(operators.values())
    total_n2 = sum(operands.values())
    vocab = n1 + n2
    length = total_n1 + total_n2
    volume = length * math.log2(vocab) if vocab > 0 else 0.0
    difficulty = (n1 / 2.0) * (total_n2 / n2) if n2 > 0 else 0.0
    effort = difficulty * volume
    bugs = volume / 3000.0
    return {
        "n1": n1,
        "n2": n2,
        "N1": total_n1,
        "N2": total_n2,
        "vocabulary": vocab,
        "length": length,
        "volume": round(volume, 2),
        "difficulty": round(difficulty, 2),
        "effort": round(effort, 2),
        "estimated_bugs": round(bugs, 4),
    }


def run_experiment() -> dict:
    sample = (
        "def binary_search(arr, target):\n"
        "    lo, hi = 0, len(arr) - 1\n"
        "    while lo <= hi:\n"
        "        mid = (lo + hi) // 2\n"
        "        if arr[mid] == target:\n"
        "            return mid\n"
        "        if arr[mid] < target:\n"
        "            lo = mid + 1\n"
        "        else:\n"
        "            hi = mid - 1\n"
        "    return -1\n"
    )
    metrics = compute_halstead(sample)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"target": "binary_search"},
        metrics=metrics,
        observations=[
            f"Computed vocabulary={metrics['vocabulary']}, length={metrics['length']}, volume={metrics['volume']}.",
            f"Halstead difficulty={metrics['difficulty']} yields effort={metrics['effort']}.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
