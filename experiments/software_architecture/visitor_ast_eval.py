"""Safe arithmetic expression evaluator using Python's ast.NodeVisitor."""

from __future__ import annotations

import ast
import operator
from collections.abc import Callable
from typing import ClassVar

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-013",
    "title": "Safe AST Visitor Arithmetic Evaluator",
    "category": "software_architecture",
    "problem_statement": (
        "Evaluate user-supplied arithmetic formulas safely without calling eval(), "
        "allowing only numeric literals, approved variables, and whitelisted operators."
    ),
    "explanation": (
        "SafeEvaluator subclasses ast.NodeVisitor and parses formulas with mode='eval'. "
        "It explicitly dispatches Expression, Constant, Name, UnaryOp, and BinOp against "
        "allow-listed operator dicts, rejecting calls, attributes, and imports immediately."
    ),
    "time_complexity": "O(n) AST traversal for n syntax nodes",
    "space_complexity": "O(d) recursion depth for expression nesting d",
    "applications": [
        "Spreadsheet/KPI formula engines accepting untrusted user rules",
        "Safe configuration math expressions (e.g. timeouts and thresholds)",
        "Static analysis and domain-specific query compilation passes",
    ],
    "limitations": [
        "Unbounded exponentiation (e.g. 9**9**9) requires explicit operand bounds in production.",
        "Only supports scalar numeric arithmetic; no indexing, strings, or function calls.",
    ],
    "example_input": "expr='(base + bonus) * 1.15 - tax', vars={'base': 100, 'bonus': 20, 'tax': 8}",
    "example_output": "result=130.0; '__import__(\"os\")' rejected with ValueError",
}


class SafeEvaluator(ast.NodeVisitor):
    """AST Visitor permitting only safe numeric arithmetic and named variables."""

    _BIN_OPS: ClassVar[dict[type[ast.operator], Callable[[float, float], float]]] = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
    }
    _UNARY_OPS: ClassVar[dict[type[ast.unaryop], Callable[[float], float]]] = {
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
    }

    def __init__(self, variables: dict[str, float] | None = None) -> None:
        self._vars = variables or {}

    def evaluate(self, expression: str) -> float:
        tree = ast.parse(expression, mode="eval")
        return float(self.visit(tree))

    def visit_Expression(self, node: ast.Expression) -> float:
        return float(self.visit(node.body))

    def visit_Constant(self, node: ast.Constant) -> float:
        if isinstance(node.value, bool) or not isinstance(node.value, int | float):
            raise ValueError(f"unsupported literal: {node.value!r}")
        return float(node.value)

    def visit_Name(self, node: ast.Name) -> float:
        if node.id not in self._vars:
            raise ValueError(f"unknown variable: {node.id}")
        return float(self._vars[node.id])

    def visit_UnaryOp(self, node: ast.UnaryOp) -> float:
        op_fn = self._UNARY_OPS.get(type(node.op))
        if op_fn is None:
            raise ValueError(f"disallowed unary op: {type(node.op).__name__}")
        return op_fn(self.visit(node.operand))

    def visit_BinOp(self, node: ast.BinOp) -> float:
        op_fn = self._BIN_OPS.get(type(node.op))
        if op_fn is None:
            raise ValueError(f"disallowed binary op: {type(node.op).__name__}")
        left = self.visit(node.left)
        right = self.visit(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 12:
            raise ValueError("exponent magnitude exceeds safety cap of 12")
        return op_fn(left, right)

    def generic_visit(self, node: ast.AST) -> float:
        raise ValueError(f"disallowed AST node: {type(node).__name__}")


def run_experiment() -> dict:
    evaluator = SafeEvaluator({"base": 100.0, "bonus": 20.0, "tax": 8.0})
    value = evaluator.evaluate("(base + bonus) * 1.15 - tax")
    blocked = False
    try:
        evaluator.evaluate("__import__('os').system('echo nope')")
    except ValueError:
        blocked = True

    return build_result(
        task_id="SA-013",
        title=EXPERIMENT_META["title"],
        parameters={"expression": "(base + bonus) * 1.15 - tax"},
        metrics={
            "evaluated_value": round(value, 6),
            "unsafe_call_blocked": blocked,
        },
        observations=[
            "Visitor pattern separated syntax traversal from evaluation policy cleanly.",
            "Call and Attribute AST nodes failed closed via generic_visit without executing code.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
