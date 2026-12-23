"""AST static analyzer detecting dynamic string SQL injection risks."""

from __future__ import annotations

import ast
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-012",
    "title": "SQL AST Injection Auditor",
    "category": "security_cryptography",
    "problem_statement": (
        "Statically scan Python source code using the ast module to flag cursor.execute() "
        "calls built via f-strings, %-formatting, .format(), or string concatenation."
    ),
    "explanation": (
        "Walking Call nodes matching execute/executemany inspects the first SQL argument. "
        "Plain string constants are safe; JoinedStr (f-string), BinOp(Mod/Add), and "
        ".format() calls raise structured findings with line numbers and risk patterns."
    ),
    "time_complexity": "O(n) over parsed AST node count",
    "space_complexity": "O(n) AST representation",
    "applications": [
        "CI security linters for Python repositories",
        "Pre-commit database query safety checks",
        "Code review training for parameterized SQL",
    ],
    "limitations": [
        "Intraprocedural check does not trace tainted variables assigned in earlier lines.",
        "May flag intentional dynamic table-name allowlists if not parameterized/annotated.",
    ],
    "example_input": "cursor.execute(f'SELECT * FROM users WHERE name = {name}')",
    "example_output": "finding with line=1, pattern='f_string_sql'",
}

EXEC_METHODS = {"execute", "executemany"}


def audit_sql_source(source: str) -> list[dict[str, Any]]:
    """Return SQL injection risk findings discovered in Python source AST."""
    tree = ast.parse(source)
    findings: list[dict[str, Any]] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if not isinstance(node.func, ast.Attribute) or node.func.attr not in EXEC_METHODS:
            continue
        if not node.args:
            continue
        arg = node.args[0]
        pattern: str | None = None
        if isinstance(arg, ast.JoinedStr):
            pattern = "f_string_sql"
        elif isinstance(arg, ast.BinOp) and isinstance(arg.op, ast.Mod):
            pattern = "percent_format_sql"
        elif isinstance(arg, ast.BinOp) and isinstance(arg.op, ast.Add):
            pattern = "string_concat_sql"
        elif isinstance(arg, ast.Call) and isinstance(arg.func, ast.Attribute) and arg.func.attr == "format":
            pattern = "str_format_sql"
        if pattern is not None:
            findings.append({"line": node.lineno, "method": node.func.attr, "pattern": pattern})
    return sorted(findings, key=lambda item: int(item["line"]))


def run_experiment() -> dict[str, Any]:
    snippet = (
        "def queries(cur, user):\n"
        '    cur.execute("SELECT * FROM users WHERE name = ?", (user,))\n'
        '    cur.execute(f"SELECT * FROM users WHERE name = \'{user}\'")\n'
        '    cur.execute("DELETE FROM logs WHERE id = %s" % user)\n'
        '    cur.execute("SELECT * FROM t WHERE k = \'" + user + "\'")\n'
        '    cur.executemany("INSERT INTO t VALUES ({})".format(user), [])\n'
    )
    findings = audit_sql_source(snippet)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"lines_scanned": len(snippet.splitlines())},
        metrics={
            "finding_count": len(findings),
            "findings": findings,
            "patterns_detected": [f["pattern"] for f in findings],
        },
        observations=[
            "Parameterized placeholder query on line 2 produced zero warnings.",
            "All 4 dynamic query construction styles (f-string, %, +, .format) were flagged.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
