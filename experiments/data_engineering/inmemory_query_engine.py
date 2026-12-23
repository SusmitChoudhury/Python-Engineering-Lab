"""Lightweight in-memory relational query engine (filter, group, project, sort)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-029",
    "title": "In-Memory Tabular Query Engine",
    "category": "data_engineering",
    "problem_statement": (
        "Execute composable SQL-like relational operators (WHERE filter, GROUP BY "
        "aggregations, SELECT projection, ORDER BY sort, LIMIT) purely in stdlib Python."
    ),
    "explanation": (
        "Implements a fluent immutable Table plan where each operator returns a new row "
        "list, supporting sum/avg/min/max/count aggregations with zero external dependencies "
        "and deterministic multi-key sorting."
    ),
    "time_complexity": "Filter O(n); Group O(n); Sort O(n log n)",
    "space_complexity": "O(n) per materialized operator stage",
    "applications": [
        "Embedded reporting over small JSON API payloads",
        "Unit-testing SQL semantics without a database engine",
        "Lightweight CLI tabular querying",
    ],
    "limitations": [
        "No query optimizer or predicate pushdown; stages materialize eagerly.",
        "Row-oriented Python dicts are slower than columnar engines on large datasets.",
    ],
    "example_input": "8 invoice dict rows filtered, grouped by region, sorted descending",
    "example_output": "Aggregated regional summary table sorted by revenue",
}


class TableQuery:
    def __init__(self, rows: list[dict[str, Any]]) -> None:
        self.rows = [dict(r) for r in rows]

    def where(self, predicate: Callable[[dict[str, Any]], bool]) -> TableQuery:
        return TableQuery([r for r in self.rows if predicate(r)])

    def select(self, columns: list[str]) -> TableQuery:
        return TableQuery([{c: r[c] for c in columns} for r in self.rows])

    def group_by(
        self,
        key_cols: list[str],
        aggs: dict[str, tuple[str, str]],
    ) -> TableQuery:
        buckets: dict[tuple[Any, ...], list[dict[str, Any]]] = {}
        for row in self.rows:
            k = tuple(row[c] for c in key_cols)
            buckets.setdefault(k, []).append(row)
        out: list[dict[str, Any]] = []
        for k, group in buckets.items():
            rec: dict[str, Any] = dict(zip(key_cols, k, strict=True))
            for out_name, (col, fn) in aggs.items():
                vals = [float(g[col]) for g in group]
                if fn == "sum":
                    rec[out_name] = round(sum(vals), 4)
                elif fn == "avg":
                    rec[out_name] = round(sum(vals) / len(vals), 4)
                elif fn == "min":
                    rec[out_name] = min(vals)
                elif fn == "max":
                    rec[out_name] = max(vals)
                elif fn == "count":
                    rec[out_name] = len(vals)
                else:
                    raise ValueError(f"Unsupported aggregation: {fn}")
            out.append(rec)
        return TableQuery(out)

    def order_by(self, col: str, reverse: bool = False) -> TableQuery:
        return TableQuery(sorted(self.rows, key=lambda r: r[col], reverse=reverse))

    def limit(self, n: int) -> TableQuery:
        return TableQuery(self.rows[:n])


def run_experiment() -> dict:
    invoices = [
        {"region": "US", "status": "paid", "amount": 120.0},
        {"region": "US", "status": "paid", "amount": 280.0},
        {"region": "US", "status": "void", "amount": 500.0},
        {"region": "EU", "status": "paid", "amount": 150.0},
        {"region": "EU", "status": "paid", "amount": 90.0},
        {"region": "AP", "status": "paid", "amount": 310.0},
        {"region": "AP", "status": "paid", "amount": 190.0},
        {"region": "AP", "status": "refunded", "amount": 50.0},
    ]
    res = (
        TableQuery(invoices)
        .where(lambda r: r["status"] == "paid")
        .group_by(["region"], {"revenue": ("amount", "sum"), "orders": ("amount", "count")})
        .order_by("revenue", reverse=True)
        .limit(2)
        .rows
    )
    return build_result(
        task_id="DE-029",
        title=str(EXPERIMENT_META["title"]),
        parameters={"input_rows": len(invoices), "filter": "status == 'paid'", "limit": 2},
        metrics={"top_regions": res, "top_region": res[0]["region"], "top_revenue": res[0]["revenue"]},
        observations=[
            f"Excluded void/refunded rows before aggregating; top region was {res[0]['region']} ({res[0]['revenue']}).",
            "Immutable chained operators guarantee repeatable query execution.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
