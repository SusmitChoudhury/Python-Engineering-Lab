"""Spreadsheet CSV formula injection sanitizer (CWE-1236 defense)."""

from __future__ import annotations

import csv
import io
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-014",
    "title": "CSV Formula Injection Sanitizer",
    "category": "security_cryptography",
    "problem_statement": (
        "Neutralize untrusted spreadsheet cell values that begin with formula trigger "
        "characters so Excel, LibreOffice, and Google Sheets treat them as literal text."
    ),
    "explanation": (
        "Leading '=', '+', '-', '@', tab ('\\t'), or carriage return ('\\r') characters "
        "can initiate dynamic formulas or DDE execution. Prefixing a leading single quote "
        "defuses formula evaluation while preserving legitimate numeric values if desired."
    ),
    "time_complexity": "O(total characters across rows)",
    "space_complexity": "O(total characters in sanitized CSV)",
    "applications": [
        "Exporting user-submitted logs, names, or feedback to CSV",
        "Automated analytics report downloads",
        "Preventing DDE/HYPERLINK exfiltration in spreadsheets",
    ],
    "limitations": [
        "Single-quote prefixing adds a visible apostrophe in naive plain-text CSV consumers.",
        "Does not sanitize malicious hyperlinks inside native .xlsx XML formula tags.",
    ],
    "example_input": "cell='=HYPERLINK(\"http://evil\", \"click\")'",
    "example_output": "\"'=HYPERLINK(\\\"http://evil\\\", \\\"click\\\")\"",
}

DANGEROUS_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def sanitize_csv_cell(value: Any, *, preserve_numbers: bool = True) -> str:
    if preserve_numbers and isinstance(value, (int, float)) and not isinstance(value, bool):
        return str(value)
    text = str(value)
    stripped = text.lstrip(" ")
    if text.startswith(DANGEROUS_PREFIXES) or stripped.startswith(DANGEROUS_PREFIXES):
        return "'" + text
    return text


def render_safe_csv(rows: list[list[Any]]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    for row in rows:
        writer.writerow([sanitize_csv_cell(cell) for cell in row])
    return buf.getvalue()


def run_experiment() -> dict[str, Any]:
    rows: list[list[Any]] = [
        ["user", "score", "note"],
        ["alice", -42, '=CMD|" /C calc"!A0'],
        ["bob", 99.5, "+1+1"],
        ["carol", 75, "@SUM(1+1)"],
        ["dave", 80, "  =1+2"],
    ]
    csv_text = render_safe_csv(rows)
    neutralized = sum(
        1 for line in csv_text.splitlines()[1:] if "'" in line
    )
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"row_count": len(rows) - 1},
        metrics={
            "neutralized_rows": neutralized,
            "numeric_negative_preserved": ",-42," in csv_text,
            "safe_csv_preview": csv_text.strip(),
        },
        observations=[
            "Every dangerous leading trigger (=, +, @, leading-space =) was prefixed with quote.",
            "Typed numeric value -42 remained unquoted so downstream numeric columns stay valid.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
