"""AST-based McCabe cyclomatic complexity analyzer for Python functions."""

from __future__ import annotations

import ast

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-010",
    "title": "Cyclomatic Complexity",
    "category": "testing_quality",
    "problem_statement": (
        "Compute McCabe cyclomatic complexity for every function and method in a Python "
        "module via AST traversal without importing or executing the code."
    ),
    "explanation": (
        "Cyclomatic complexity starts at 1 per function and adds 1 for each decision point "
        "(if, for, while, except, with, comprehensions, ternary, boolean operator operand, "
        "match case). It lower-bounds the independent paths needed for full branch testing."
    ),
    "time_complexity": "O(N) in AST nodes",
    "space_complexity": "O(N) for parsed AST and per-function scores",
    "applications": [
        "Enforcing maintainability thresholds during code review",
        "Prioritizing complex functions for refactoring and unit tests",
        "Tracking technical debt evolution across commits",
    ],
    "limitations": [
        "Static complexity ignores cognitive load such as deep nesting depth.",
        "Lookup tables or polymorphism can hide branching outside a single function.",
    ],
    "example_input": "Module containing simple helper and nested branching function",
    "example_output": "Per-function complexity scores and max/average summary",
}


def function_complexity(node: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    """Calculate McCabe cyclomatic complexity for a single function AST node."""
    score = 1
    for child in ast.walk(node):
        if isinstance(
            child,
            (
                ast.If,
                ast.For,
                ast.AsyncFor,
                ast.While,
                ast.ExceptHandler,
                ast.IfExp,
                ast.match_case,
            ),
        ):
            score += 1
        elif isinstance(child, ast.BoolOp):
            score += len(child.values) - 1
        elif isinstance(child, ast.comprehension):
            score += 1 + len(child.ifs)
    return score


def analyze_source(source: str) -> dict[str, int]:
    """Return mapping of function name to cyclomatic complexity for source."""
    tree = ast.parse(source)
    scores: dict[str, int] = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            scores[node.name] = function_complexity(node)
    return scores


def run_experiment() -> dict:
    sample = (
        "def add(a, b):\n"
        "    return a + b\n\n"
        "def classify(items):\n"
        "    out = []\n"
        "    for x in items:\n"
        "        if x > 0 and x < 10:\n"
        "            out.append('small')\n"
        "        elif x >= 10:\n"
        "            out.append('large')\n"
        "        else:\n"
        "            out.append('nonpos')\n"
        "    return [s for s in out if s != 'nonpos']\n"
    )
    scores = analyze_source(sample)
    avg = round(sum(scores.values()) / len(scores), 2)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"functions_analyzed": len(scores)},
        metrics={
            "scores": scores,
            "max_complexity": max(scores.values()),
            "avg_complexity": avg,
        },
        observations=[
            f"Simple add() scored {scores['add']}; branching classify() scored {scores['classify']}.",
            "AST inspection computes exact branch counts without executing target source.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
