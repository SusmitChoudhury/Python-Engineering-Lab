"""Structural pattern matching (match/case) for command and expression AST dispatch."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-013",
    "title": "Structural Match/Case AST Dispatch",
    "category": "python_internals",
    "problem_statement": (
        "Dispatch heterogeneous command dictionaries and recursive arithmetic AST nodes "
        "with explicit shape validation, guards, and clear error reporting."
    ),
    "explanation": (
        "PEP 634 structural pattern matching destructures sequences, mappings, and "
        "dataclasses in a single declarative statement while attaching boolean guard "
        "clauses to reject malformed payloads or division by zero."
    ),
    "time_complexity": "O(N) for evaluating an AST with N nodes",
    "space_complexity": "O(H) recursion stack for tree height H",
    "applications": [
        "CLI and RPC message envelope routers",
        "Expression evaluators and query planners",
        "Protocol state-machine event dispatchers",
    ],
    "limitations": [
        "Pattern clauses execute top-to-bottom so specific patterns must precede general ones.",
        "Deeply nested ASTs can approach Python's recursion limit without iterative flattening.",
    ],
    "example_input": "BinOp('+', Literal(2), BinOp('*', Literal(3), Literal(4)))",
    "example_output": "14.0; command {'op': 'scale', 'values': [1, 2], 'factor': 3} -> [3, 6]",
}


@dataclass(frozen=True, slots=True)
class Literal:
    value: float


@dataclass(frozen=True, slots=True)
class BinOp:
    op: str
    left: Expr
    right: Expr


type Expr = Literal | BinOp


def eval_expr(node: Expr) -> float:
    """Recursively evaluate an arithmetic expression AST using match/case."""
    match node:
        case Literal(value=v):
            return float(v)
        case BinOp(op="+", left=left, right=right):
            return eval_expr(left) + eval_expr(right)
        case BinOp(op="-", left=left, right=right):
            return eval_expr(left) - eval_expr(right)
        case BinOp(op="*", left=left, right=right):
            return eval_expr(left) * eval_expr(right)
        case BinOp(op="/", left=left, right=right):
            denom = eval_expr(right)
            if denom == 0.0:
                raise ZeroDivisionError("division by zero in AST")
            return eval_expr(left) / denom
        case BinOp(op=op):
            raise ValueError(f"Unsupported operator: {op}")


def dispatch_command(payload: dict[str, Any]) -> Any:
    """Route structured dictionary commands with sequence/mapping patterns and guards."""
    match payload:
        case {"op": "sum", "values": [*nums]} if all(isinstance(n, (int, float)) for n in nums):
            return sum(nums)
        case {"op": "scale", "values": [*nums], "factor": int() | float() as factor}:
            return [n * factor for n in nums]
        case {"op": "rename", "from": str(src), "to": str(dst)} if src != dst:
            return {"renamed": f"{src}->{dst}"}
        case {"op": op}:
            raise ValueError(f"Invalid or malformed command: {op}")
        case _:
            raise ValueError("Missing 'op' field")


def run_experiment() -> dict:
    expr = BinOp("+", Literal(2), BinOp("*", Literal(3), Literal(4)))
    commands = [
        {"op": "sum", "values": [1, 2, 3, 4]},
        {"op": "scale", "values": [2, 5], "factor": 3},
        {"op": "rename", "from": "old.txt", "to": "new.txt"},
    ]
    results = [dispatch_command(cmd) for cmd in commands]
    rejected = 0
    for bad in ({"op": "rename", "from": "a", "to": "a"}, {"other": 1}):
        try:
            dispatch_command(bad)
        except ValueError:
            rejected += 1
    return build_result(
        task_id="PI-013",
        title=str(EXPERIMENT_META["title"]),
        parameters={"command_count": len(commands)},
        metrics={
            "ast_result": eval_expr(expr),
            "command_results": results,
            "rejected_payloads": rejected,
        },
        observations=[
            "Structural dataclass patterns evaluated the arithmetic AST cleanly.",
            "Guard clauses filtered no-op renames and missing-key envelopes without nested ifs.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
