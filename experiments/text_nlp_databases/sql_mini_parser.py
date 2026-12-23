"""Mini SQL parser for SELECT / FROM / WHERE / ORDER BY / LIMIT queries."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-021",
    "title": "SQL Mini Parser",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Parse a clean SQL subset (SELECT columns, FROM table, optional WHERE predicates "
        "joined by AND, ORDER BY ASC/DESC, and LIMIT) into a typed AST dataclass."
    ),
    "explanation": (
        "Separating query parsing from execution lets planners inspect column projections, "
        "filter predicates, and sort keys before touching rows. Regex clause slicing plus "
        "typed literal coercion keeps the grammar compact and strictly validated."
    ),
    "time_complexity": "O(Q) in query characters",
    "space_complexity": "O(Q) AST representation",
    "applications": [
        "Front-end AST for embedded in-memory analytics engines",
        "Static linting of simple read-only SQL templates",
        "Teaching lexer/parser fundamentals on a familiar language",
    ],
    "limitations": [
        "Supports conjunctive AND filters only (no JOIN, OR, GROUP BY, or subqueries).",
        "Identifiers must be alphanumeric plus underscores.",
    ],
    "example_input": "SELECT name, score FROM users WHERE score >= 80 AND active = true ORDER BY score DESC LIMIT 5",
    "example_output": "Structured SelectQuery AST dict",
}

_QUERY_RE = re.compile(
    r"^\s*SELECT\s+(?P<cols>.+?)\s+FROM\s+(?P<table>\w+)"
    r"(?:\s+WHERE\s+(?P<where>.+?))?"
    r"(?:\s+ORDER\s+BY\s+(?P<order>\w+)(?:\s+(?P<dir>ASC|DESC))?)?"
    r"(?:\s+LIMIT\s+(?P<limit>\d+))?\s*;?\s*$",
    re.IGNORECASE,
)
_PRED_RE = re.compile(r"^\s*(?P<col>\w+)\s*(?P<op>>=|<=|!=|=|>|<)\s*(?P<val>.+?)\s*$")


@dataclass(frozen=True)
class Predicate:
    """Single comparison filter predicate."""

    column: str
    op: str
    value: Any


@dataclass(frozen=True)
class SelectQuery:
    """Parsed AST for a simple SELECT statement."""

    columns: list[str]
    table: str
    where: list[Predicate] = field(default_factory=list)
    order_by: str | None = None
    descending: bool = False
    limit: int | None = None


def _parse_literal(raw: str) -> Any:
    token = raw.strip()
    if (token.startswith("'") and token.endswith("'")) or (token.startswith('"') and token.endswith('"')):
        return token[1:-1]
    low = token.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    try:
        return float(token) if "." in token else int(token)
    except ValueError:
        return token


def parse_select(sql: str) -> SelectQuery:
    """Parse a SELECT query string into a SelectQuery AST or raise ValueError."""
    match = _QUERY_RE.match(sql)
    if not match:
        raise ValueError(f"unsupported or malformed SQL: {sql!r}")
    cols = [c.strip() for c in match.group("cols").split(",") if c.strip()]
    if not cols:
        raise ValueError("SELECT column list cannot be empty")
    predicates: list[Predicate] = []
    if match.group("where"):
        for part in re.split(r"\bAND\b", match.group("where"), flags=re.IGNORECASE):
            pm = _PRED_RE.match(part)
            if not pm:
                raise ValueError(f"invalid WHERE predicate: {part!r}")
            predicates.append(Predicate(pm.group("col"), pm.group("op"), _parse_literal(pm.group("val"))))
    direction = (match.group("dir") or "ASC").upper()
    limit = int(match.group("limit")) if match.group("limit") else None
    return SelectQuery(
        columns=cols,
        table=match.group("table"),
        where=predicates,
        order_by=match.group("order"),
        descending=direction == "DESC",
        limit=limit,
    )


def run_experiment() -> dict:
    sql = "SELECT name, score FROM users WHERE score >= 80 AND active = true ORDER BY score DESC LIMIT 5;"
    ast_q = parse_select(sql)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"sql": sql},
        metrics={
            "columns": ast_q.columns,
            "table": ast_q.table,
            "predicate_count": len(ast_q.where),
            "order_by": ast_q.order_by,
            "descending": ast_q.descending,
            "limit": ast_q.limit,
        },
        observations=[
            f"Parsed projection {ast_q.columns} on table '{ast_q.table}' with {len(ast_q.where)} filters.",
            "Literal coercion converted 80 -> int and true -> bool cleanly.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
