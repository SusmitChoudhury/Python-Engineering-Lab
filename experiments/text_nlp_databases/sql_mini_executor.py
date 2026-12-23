"""In-memory SQL query executor powered by the SelectQuery AST parser."""

from __future__ import annotations

import operator
from collections.abc import Callable
from typing import Any

from experiments._base import build_result, emit_json
from experiments.text_nlp_databases.sql_mini_parser import Predicate, SelectQuery, parse_select

EXPERIMENT_META = {
    "id": "TN-022",
    "title": "In-Memory SQL Query Executor",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Execute parsed SelectQuery ASTs against in-memory row tables with WHERE "
        "predicate evaluation, sorting, column projection, and LIMIT slicing."
    ),
    "explanation": (
        "Evaluates filters in a single scan over the target table, sorts matching rows "
        "by order_by when specified, projects requested columns (or '*'), and applies "
        "limit last so ordering happens across the full filtered set."
    ),
    "time_complexity": "O(N log N) when ORDER BY is present; O(N) otherwise",
    "space_complexity": "O(matching rows)",
    "applications": [
        "Embedded query layers over JSON/dict tables",
        "Unit-test SQL fixtures without external databases",
        "Read-only telemetry filtering CLIs",
    ],
    "limitations": [
        "Full-table scan without index optimization.",
        "Only supports single-table queries without aggregates or joins.",
    ],
    "example_input": "SELECT name, score FROM users WHERE score >= 80 AND active = true ORDER BY score DESC LIMIT 2",
    "example_output": "Top 2 active users with score >= 80 sorted descending",
}

_OPS: dict[str, Callable[[Any, Any], bool]] = {
    "=": operator.eq,
    "!=": operator.ne,
    ">": operator.gt,
    ">=": operator.ge,
    "<": operator.lt,
    "<=": operator.le,
}


def _matches(row: dict[str, Any], predicates: list[Predicate]) -> bool:
    for pred in predicates:
        if pred.column not in row:
            return False
        op_fn = _OPS.get(pred.op)
        if op_fn is None or not op_fn(row[pred.column], pred.value):
            return False
    return True


def execute_select(tables: dict[str, list[dict[str, Any]]], sql: str) -> list[dict[str, Any]]:
    query: SelectQuery = parse_select(sql)
    if query.table not in tables:
        raise KeyError(f"Unknown table: {query.table}")
    rows = [r for r in tables[query.table] if _matches(r, query.where)]
    if query.order_by:
        col = query.order_by
        rows.sort(key=lambda r: r.get(col), reverse=query.descending)
    if query.limit is not None:
        rows = rows[: query.limit]
    if query.columns == ["*"]:
        return [dict(r) for r in rows]
    return [{c: r.get(c) for c in query.columns} for r in rows]


def run_experiment() -> dict:
    tables = {
        "users": [
            {"name": "Ada", "score": 95, "active": True},
            {"name": "Bob", "score": 72, "active": True},
            {"name": "Carol", "score": 88, "active": False},
            {"name": "Dave", "score": 91, "active": True},
        ]
    }
    sql = "SELECT name, score FROM users WHERE score >= 80 AND active = true ORDER BY score DESC LIMIT 2"
    rows = execute_select(tables, sql)

    return build_result(
        task_id="TN-022",
        title=str(EXPERIMENT_META["title"]),
        parameters={"table_rows": len(tables["users"])},
        metrics={
            "returned_rows": len(rows),
            "top_user": rows[0]["name"] if rows else None,
            "top_score": rows[0]["score"] if rows else None,
            "projected_columns": list(rows[0].keys()) if rows else [],
        },
        observations=[
            "Filtered active users with score >= 80 before sorting descending and applying LIMIT 2.",
            "Projection returned only requested 'name' and 'score' columns.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
