"""AST parameter and return type-annotation coverage auditor."""

from __future__ import annotations

import ast
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-016",
    "title": "Type Hint Auditor",
    "category": "testing_quality",
    "problem_statement": (
        "Measure the percentage of function parameters (excluding self/cls) and return "
        "values carrying explicit PEP 484 type annotations via AST inspection."
    ),
    "explanation": (
        "Gradual typing pays off fastest when coverage is tracked quantitatively. Inspecting "
        "ast.arguments and node.returns reveals unannotated signatures quickly before "
        "running slower whole-program type checkers like mypy or pyright."
    ),
    "time_complexity": "O(N) in AST nodes",
    "space_complexity": "O(F) for per-function annotation summaries",
    "applications": [
        "Ratcheting type-hint coverage upward in legacy codebases",
        "Pre-commit feedback on newly added untyped public functions",
        "Generating typedness metrics for engineering scorecards",
    ],
    "limitations": [
        "Does not verify annotation soundness or catch overly broad Any usage.",
        "Ignores legacy PEP 484 type comments.",
    ],
    "example_input": "Module mixing fully typed, partially typed, and untyped functions",
    "example_output": "Parameter/return coverage ratios and unannotated function list",
}


def audit_type_hints(source: str) -> dict[str, Any]:
    """Return parameter, return, and overall annotation coverage ratios."""
    tree = ast.parse(source)
    params_total = 0
    params_typed = 0
    returns_total = 0
    returns_typed = 0
    incomplete: list[str] = []

    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        all_args = [
            *node.args.posonlyargs,
            *node.args.args,
            *node.args.kwonlyargs,
        ]
        if node.args.vararg:
            all_args.append(node.args.vararg)
        if node.args.kwarg:
            all_args.append(node.args.kwarg)
        checked = [a for a in all_args if a.arg not in {"self", "cls"}]
        typed_here = sum(1 for a in checked if a.annotation is not None)
        params_total += len(checked)
        params_typed += typed_here
        returns_total += 1
        ret_ok = node.returns is not None
        if ret_ok:
            returns_typed += 1
        if typed_here < len(checked) or not ret_ok:
            incomplete.append(node.name)

    total_slots = params_total + returns_total
    typed_slots = params_typed + returns_typed
    return {
        "params_total": params_total,
        "params_typed": params_typed,
        "returns_total": returns_total,
        "returns_typed": returns_typed,
        "overall_coverage": round(typed_slots / total_slots, 4) if total_slots else 1.0,
        "incomplete_functions": sorted(incomplete),
    }


def run_experiment() -> dict:
    sample = (
        "class Calc:\n"
        "    def add(self, a: int, b: int) -> int:\n"
        "        return a + b\n\n"
        "def scale(value: float, factor=2.0):\n"
        "    return value * factor\n\n"
        "def legacy(x, y):\n"
        "    return x - y\n"
    )
    report = audit_type_hints(sample)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"excluded_names": ["self", "cls"]},
        metrics=report,
        observations=[
            f"Overall annotation coverage was {report['overall_coverage'] * 100:.1f}% ({report['params_typed']}/{report['params_total']} params, {report['returns_typed']}/{report['returns_total']} returns).",
            f"Incomplete signatures detected: {', '.join(report['incomplete_functions'])}.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
