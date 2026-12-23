"""Column data type inference engine for raw CSV/JSON string records."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-011",
    "title": "Column Dtype Inference Engine",
    "category": "data_engineering",
    "problem_statement": (
        "Infer strict logical column types (boolean, integer, float, timestamp, string, "
        "or empty) from untyped string or JSON records with confidence ratios."
    ),
    "explanation": (
        "Tests each non-null value against an ordered specificity lattice "
        "(boolean -> int -> float -> ISO-8601 timestamp -> string) and promotes mixed "
        "numeric columns safely (int + float -> float, conflicting types -> string)."
    ),
    "time_complexity": "O(n * c) across n records and c columns",
    "space_complexity": "O(c) schema summary state",
    "applications": [
        "Schema-on-read CSV/JSON ingestion bootstrap",
        "Automated DDL generation for staging tables",
        "Detecting silent numeric-to-string type drift",
    ],
    "limitations": [
        "Leading-zero identifiers like ZIP codes may look like integers unless flagged.",
        "Sampling only head rows can miss rare late-file string anomalies.",
    ],
    "example_input": "6 untyped event dicts with booleans, ints, floats, timestamps, and nulls",
    "example_output": "Exact inferred dtype and non-null count per column",
}

_BOOL_LITERALS = {"true", "false", "yes", "no"}
_INT_RE = re.compile(r"^[+-]?\d+$")
_FLOAT_RE = re.compile(r"^[+-]?(\d+\.\d*|\.\d+|\d+)([eE][+-]?\d+)?$")


def _classify_scalar(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "float"
    text = str(value).strip()
    if text == "" or text.lower() in {"null", "none", "nan"}:
        return "null"
    if text.lower() in _BOOL_LITERALS:
        return "boolean"
    if _INT_RE.match(text):
        return "integer"
    if _FLOAT_RE.match(text):
        return "float"
    try:
        datetime.fromisoformat(text.replace("Z", "+00:00"))
        return "timestamp"
    except ValueError:
        return "string"


def infer_schema(records: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Infer logical dtype, nullability, and observed value counts per column."""
    cols: list[str] = []
    seen_cols: set[str] = set()
    for rec in records:
        for key in rec:
            if key not in seen_cols:
                seen_cols.add(key)
                cols.append(key)

    schema: dict[str, dict[str, Any]] = {}
    for col in cols:
        counts: dict[str, int] = {}
        nulls = 0
        for rec in records:
            kind = _classify_scalar(rec.get(col))
            if kind == "null":
                nulls += 1
            else:
                counts[kind] = counts.get(kind, 0) + 1
        kinds = set(counts)
        if not kinds:
            inferred = "empty"
        elif len(kinds) == 1:
            inferred = next(iter(kinds))
        elif kinds == {"integer", "float"}:
            inferred = "float"
        else:
            inferred = "string"
        total_non_null = sum(counts.values())
        dominant = max(counts.values(), default=0)
        schema[col] = {
            "dtype": inferred,
            "nullable": nulls > 0,
            "non_null_count": total_non_null,
            "purity": 1.0 if total_non_null == 0 else round(dominant / total_non_null, 4),
        }
    return schema


def run_experiment() -> dict:
    records = [
        {"id": "101", "active": "true", "score": "92", "ts": "2025-01-01T12:00:00Z", "note": "ok", "code": "007"},
        {"id": "102", "active": "false", "score": "88.5", "ts": "2025-01-02T08:30:00Z", "note": None, "code": "abc"},
        {"id": "103", "active": "yes", "score": "75", "ts": "2025-01-03T09:15:00+00:00", "note": "retry", "code": "123"},
        {"id": "104", "active": "no", "score": "", "ts": "2025-01-04T11:00:00Z", "note": "done", "code": "456"},
        {"id": "105", "active": "true", "score": "1e2", "ts": "2025-01-05T14:20:00Z", "note": "ok", "code": "789"},
        {"id": "106", "active": "false", "score": "91.0", "ts": "2025-01-06T16:45:00Z", "note": "ok", "code": "xyz"},
    ]
    schema = infer_schema(records)
    return build_result(
        task_id="DE-011",
        title=str(EXPERIMENT_META["title"]),
        parameters={"sample_records": len(records)},
        metrics={
            "inferred_dtypes": {k: v["dtype"] for k, v in schema.items()},
            "nullable_columns": [k for k, v in schema.items() if v["nullable"]],
            "column_count": len(schema),
        },
        observations=[
            "Promoted mixed integer/float 'score' column to float without losing precision.",
            "Fell back to string on heterogeneous 'code' column while detecting ISO timestamps.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
