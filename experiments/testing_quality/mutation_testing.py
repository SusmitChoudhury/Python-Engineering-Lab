"""AST operator mutation testing mini-runner for test-suite strength scoring."""

from __future__ import annotations

import ast
from collections.abc import Callable
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-002",
    "title": "Mutation Testing",
    "category": "testing_quality",
    "problem_statement": (
        "Inject single-site AST binary and comparison operator mutants into Python source "
        "and measure the fraction killed by a supplied unit test suite."
    ),
    "explanation": (
        "Line coverage proves code ran, not that assertions verified behavior. Mutation "
        "testing swaps operators (+ to -, < to <=, == to !=) to generate synthetic faults; "
        "a high mutation score indicates assertions catch subtle logic regressions."
    ),
    "time_complexity": "O(M * T) where M is mutants and T is test runtime",
    "space_complexity": "O(S) for AST copy of source text",
    "applications": [
        "Auditing weak assertions in critical pricing or auth code",
        "Benchmarking property tests against example-based tests",
        "Identifying equivalent or dead conditional branches",
    ],
    "limitations": [
        "Equivalent mutants distort the score downward.",
        "Dynamic exec runs in-process without sandboxing untrusted code.",
    ],
    "example_input": "discount_price(price, pct) source and 3 assertion checks",
    "example_output": "Killed vs survived mutant breakdown and mutation score",
}

_BIN_SWAPS: dict[type[ast.operator], type[ast.operator]] = {
    ast.Add: ast.Sub,
    ast.Sub: ast.Add,
    ast.Mult: ast.FloorDiv,
}

_CMP_SWAPS: dict[type[ast.cmpop], type[ast.cmpop]] = {
    ast.Lt: ast.LtE,
    ast.LtE: ast.Lt,
    ast.Gt: ast.GtE,
    ast.GtE: ast.Gt,
    ast.Eq: ast.NotEq,
    ast.NotEq: ast.Eq,
}


def generate_mutants(source: str) -> list[tuple[str, str]]:
    """Return list of (label, mutated_source) pairs by mutating one operator at a time."""
    base_tree = ast.parse(source)
    sites: list[tuple[int, str]] = []
    for idx, node in enumerate(ast.walk(base_tree)):
        if isinstance(node, ast.BinOp) and type(node.op) in _BIN_SWAPS:
            sites.append((idx, f"binop:{type(node.op).__name__}"))
        elif isinstance(node, ast.Compare):
            for op in node.ops:
                if type(op) in _CMP_SWAPS:
                    sites.append((idx, f"cmpop:{type(op).__name__}"))
                    break

    mutants: list[tuple[str, str]] = []
    for target_idx, desc in sites:
        tree = ast.parse(source)
        for idx, node in enumerate(ast.walk(tree)):
            if idx != target_idx:
                continue
            if isinstance(node, ast.BinOp) and type(node.op) in _BIN_SWAPS:
                new_op = _BIN_SWAPS[type(node.op)]()
                mutants.append((f"{desc}->{type(new_op).__name__}@{target_idx}", ""))
                node.op = new_op
            elif isinstance(node, ast.Compare):
                for op_i, op in enumerate(node.ops):
                    if type(op) in _CMP_SWAPS:
                        new_cmp = _CMP_SWAPS[type(op)]()
                        node.ops[op_i] = new_cmp
                        mutants.append((f"{desc}->{type(new_cmp).__name__}@{target_idx}", ""))
                        break
            break
        mutants[-1] = (mutants[-1][0], ast.unparse(tree))
    return mutants


def run_mutation_suite(
    source: str,
    func_name: str,
    checks: Callable[[Callable[..., Any]], bool],
) -> dict[str, Any]:
    """Evaluate checks against each mutant; return killed/survived counts and score."""
    mutants = generate_mutants(source)
    killed: list[str] = []
    survived: list[str] = []
    for label, mutated_src in mutants:
        ns: dict[str, Any] = {}
        try:
            exec(compile(mutated_src, "<mutant>", "exec"), ns)
            passed = bool(checks(ns[func_name]))
        except Exception:
            passed = False
        if passed:
            survived.append(label)
        else:
            killed.append(label)
    total = len(mutants)
    score = round(len(killed) / total, 4) if total else 1.0
    return {
        "total": total,
        "killed": len(killed),
        "survived": len(survived),
        "score": score,
        "survived_labels": survived,
    }


def run_experiment() -> dict:
    sample_source = (
        "def classify_discount(price, threshold):\n"
        "    if price >= threshold:\n"
        "        return price - 10\n"
        "    return price + 5\n"
    )

    def checks(fn: Callable[..., Any]) -> bool:
        return fn(100, 100) == 90 and fn(50, 100) == 55

    report = run_mutation_suite(sample_source, "classify_discount", checks)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"target_function": "classify_discount", "test_cases": 2},
        metrics={
            "total_mutants": report["total"],
            "killed": report["killed"],
            "survived": report["survived"],
            "mutation_score": report["score"],
        },
        observations=[
            f"Generated {report['total']} single-site AST operator mutants.",
            f"Boundary tests killed {report['killed']}/{report['total']} mutants (score={report['score']}).",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
