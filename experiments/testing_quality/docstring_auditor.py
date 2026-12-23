"""AST docstring coverage auditor for modules, classes, and functions."""

from __future__ import annotations

import ast
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-015",
    "title": "Docstring Auditor",
    "category": "testing_quality",
    "problem_statement": (
        "Inspect a Python module AST to measure docstring presence and summary quality "
        "across module, class, and public or private function definitions."
    ),
    "explanation": (
        "Consistent docstrings power IDE tooltips, API docs, and LLM context tools. "
        "Using ast.get_docstring avoids importing target modules while flagging missing "
        "or overly terse docstrings by symbol kind."
    ),
    "time_complexity": "O(N) in AST nodes",
    "space_complexity": "O(S) for documented symbol records",
    "applications": [
        "CI documentation completeness gates for public libraries",
        "Onboarding audits highlighting undocumented entry points",
        "Verifying minimum summary length in generated catalogs",
    ],
    "limitations": [
        "Checks presence and length, not factual accuracy or parameter completeness.",
        "Dynamically generated callables are not visible in static AST.",
    ],
    "example_input": "Module with documented API class and one undocumented helper",
    "example_output": "Coverage percentage and missing symbol names",
}


def audit_docstrings(
    source: str,
    *,
    include_private: bool = False,
    min_chars: int = 8,
) -> dict[str, Any]:
    """Audit module, classes, and functions for present non-trivial docstrings."""
    tree = ast.parse(source)
    entries: list[dict[str, Any]] = []

    def _check(kind: str, name: str, node: ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        if kind != "module" and not include_private and name.startswith("_"):
            return
        doc = (ast.get_docstring(node) or "").strip()
        ok = len(doc) >= min_chars
        entries.append({"kind": kind, "name": name, "ok": ok, "length": len(doc)})

    _check("module", "<module>", tree)
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            _check("class", node.name, node)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            _check("function", node.name, node)

    total = len(entries)
    passing = sum(1 for e in entries if e["ok"])
    missing = [f"{e['kind']}:{e['name']}" for e in entries if not e["ok"]]
    return {
        "total": total,
        "documented": passing,
        "coverage": round(passing / total, 4) if total else 1.0,
        "missing": missing,
    }


def run_experiment() -> dict:
    sample = (
        '"""Sample billing helpers."""\n\n'
        "class Invoice:\n"
        '    """Represents a finalized customer invoice."""\n\n'
        "    def total(self):\n"
        '        """Compute gross invoice amount."""\n'
        "        return 0\n\n"
        "def format_tax(rate):\n"
        "    return f'{rate}%'\n\n"
        "def _internal_cache():\n"
        "    return {}\n"
    )
    pub_audit = audit_docstrings(sample, include_private=False)
    all_audit = audit_docstrings(sample, include_private=True)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"min_chars": 8},
        metrics={
            "public_coverage": pub_audit["coverage"],
            "public_missing": pub_audit["missing"],
            "all_coverage": all_audit["coverage"],
            "all_total_symbols": all_audit["total"],
        },
        observations=[
            f"Public docstring coverage is {pub_audit['coverage'] * 100:.1f}%, missing {pub_audit['missing']}.",
            f"Including private helpers shifts total symbols to {all_audit['total']} ({all_audit['coverage'] * 100:.1f}%).",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
