"""AST node counting and cyclomatic complexity inspection."""

from __future__ import annotations

import ast
from collections import Counter
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-021",
    "title": "AST Node and Complexity Inspector",
    "category": "python_internals",
    "problem_statement": (
        "Statically inspect Python source code to inventory AST node types and compute "
        "per-function McCabe cyclomatic complexity without executing the code."
    ),
    "explanation": (
        "ast.parse turns source text into a typed syntax tree. An ast.NodeVisitor walks "
        "each function definition and counts decision points (if, for, while, except, "
        "with, boolean operators, comprehensions, and match cases) starting from 1."
    ),
    "time_complexity": "O(N) for an AST containing N nodes",
    "space_complexity": "O(N) for the parsed syntax tree",
    "applications": [
        "CI code-quality gates flagging overly complex functions",
        "Safe static validation of plugin modules before import",
        "Automated docstring and import inventory tooling",
    ],
    "limitations": [
        "Dynamic constructs like eval or getattr bypass static AST inspection.",
        "Simplified McCabe score does not measure cognitive nesting depth.",
    ],
    "example_input": "source defining classify(x) and sum_even(items)",
    "example_output": "node_count, function complexity mapping, and top node types",
}

_BRANCH_NODES = (
    ast.If,
    ast.For,
    ast.AsyncFor,
    ast.While,
    ast.ExceptHandler,
    ast.IfExp,
    ast.comprehension,
    ast.match_case,
)


def compute_function_complexity(node: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    """Estimate McCabe cyclomatic complexity for a function AST node."""
    score = 1
    for child in ast.walk(node):
        if isinstance(child, _BRANCH_NODES):
            score += 1
        elif isinstance(child, ast.BoolOp):
            score += max(0, len(child.values) - 1)
    return score


def analyze_source(source: str) -> dict[str, Any]:
    """Parse source code and summarize node types plus per-function complexity."""
    tree = ast.parse(source)
    counts = Counter(type(node).__name__ for node in ast.walk(tree))
    functions: dict[str, int] = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions[node.name] = compute_function_complexity(node)
    return {
        "total_nodes": sum(counts.values()),
        "function_count": len(functions),
        "function_complexity": dict(sorted(functions.items())),
        "top_node_types": dict(counts.most_common(5)),
    }


def run_experiment() -> dict:
    sample = (
        "def classify(x: int) -> str:\n"
        "    if x < 0:\n"
        "        return 'neg'\n"
        "    elif x == 0 or x == 1:\n"
        "        return 'unit'\n"
        "    return 'pos'\n\n"
        "def sum_even(items: list[int]) -> int:\n"
        "    return sum(v for v in items if v % 2 == 0)\n"
    )
    report = analyze_source(sample)
    max_func = max(report["function_complexity"], key=report["function_complexity"].get)
    return build_result(
        task_id="PI-021",
        title=str(EXPERIMENT_META["title"]),
        parameters={"lines": len(sample.splitlines())},
        metrics={**report, "most_complex_function": max_func},
        observations=[
            f"Parsed {report['total_nodes']} AST nodes across {report['function_count']} functions safely.",
            f"'{max_func}' recorded the highest cyclomatic complexity ({report['function_complexity'][max_func]}).",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
