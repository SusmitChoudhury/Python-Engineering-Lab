"""AST auditor checking raised exception messages for length, specificity, and context."""

from __future__ import annotations

import ast
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-023",
    "title": "Error Clarity Audit",
    "category": "testing_quality",
    "problem_statement": (
        "Inspect raise statements via AST to flag bare generic exceptions, empty messages, "
        "terse non-actionable strings, or messages lacking dynamic runtime context."
    ),
    "explanation": (
        "Good error messages accelerate debugging by naming the violated constraint and "
        "the offending value. Scanning ast.Raise nodes scores exception types, message "
        "character length, and whether f-strings or format variables supply context."
    ),
    "time_complexity": "O(N) in AST nodes",
    "space_complexity": "O(R) for raise-site diagnostics",
    "applications": [
        "Linting API validation modules for actionable error strings",
        "Eliminating unhelpful 'raise Exception(\"error\")' sites",
        "Improving incident triage quality before production rollout",
    ],
    "limitations": [
        "Heuristics cannot measure true human clarity or domain accuracy.",
        "Helper factory functions wrapping exception creation hide message text.",
    ],
    "example_input": "Module containing clear contextual ValueError and terse bare Exception",
    "example_output": "Per-site clarity flags and overall clarity score",
}

_GENERIC_TYPES = {"Exception", "BaseException", "RuntimeError"}


def audit_error_messages(source: str, *, min_length: int = 12) -> dict[str, Any]:
    """Audit ast.Raise sites for specific exception classes and informative messages."""
    tree = ast.parse(source)
    sites: list[dict[str, Any]] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Raise) or node.exc is None:
            continue
        exc = node.exc
        if isinstance(exc, ast.Call) and isinstance(exc.func, ast.Name):
            exc_type = exc.func.id
            msg_node = exc.args[0] if exc.args else None
        elif isinstance(exc, ast.Name):
            exc_type = exc.id
            msg_node = None
        else:
            continue

        issues: list[str] = []
        if exc_type in _GENERIC_TYPES:
            issues.append("generic_exception_type")
        has_context = isinstance(msg_node, ast.JoinedStr)
        if msg_node is None:
            issues.append("missing_message")
            msg_len = 0
        elif isinstance(msg_node, ast.Constant) and isinstance(msg_node.value, str):
            msg_len = len(msg_node.value.strip())
            if msg_len < min_length:
                issues.append("message_too_short")
            issues.append("no_dynamic_context")
        elif isinstance(msg_node, ast.JoinedStr):
            literal_len = sum(
                len(p.value) for p in msg_node.values if isinstance(p, ast.Constant) and isinstance(p.value, str)
            )
            msg_len = literal_len
            if literal_len < min_length:
                issues.append("message_too_short")
        else:
            msg_len = -1

        sites.append(
            {
                "line": node.lineno,
                "exc_type": exc_type,
                "has_context": has_context,
                "approx_len": msg_len,
                "issues": issues,
            }
        )

    clean = sum(1 for s in sites if not s["issues"])
    score = round(clean / len(sites), 4) if sites else 1.0
    return {"raise_sites": len(sites), "clean_sites": clean, "clarity_score": score, "details": sites}


def run_experiment() -> dict:
    sample = (
        "def withdraw(balance, amount):\n"
        "    if amount <= 0:\n"
        "        raise ValueError(f'withdrawal amount must be positive, got {amount}')\n"
        "    if amount > balance:\n"
        "        raise Exception('bad')\n"
        "    return balance - amount\n"
    )
    report = audit_error_messages(sample)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"min_length": 12},
        metrics={
            "raise_sites": report["raise_sites"],
            "clean_sites": report["clean_sites"],
            "clarity_score": report["clarity_score"],
            "flagged_issues": [i for d in report["details"] for i in d["issues"]],
        },
        observations=[
            f"Scored {report['clean_sites']}/{report['raise_sites']} raise sites clean (clarity={report['clarity_score']}).",
            "Flagged generic Exception type, short string literal, and missing context.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
