"""Aligned ASCII and Markdown table formatter with automatic column alignment."""

from __future__ import annotations

from collections.abc import Sequence

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-027",
    "title": "ASCII and Markdown Table Formatter",
    "category": "automation",
    "problem_statement": (
        "Render tabular CLI diagnostics and documentation reports into cleanly padded "
        "ASCII grid tables or GitHub-Flavored Markdown tables with numeric right-alignment."
    ),
    "explanation": (
        "Column widths are computed once as the maximum string length across headers and "
        "rows. Detecting numeric columns automatically right-aligns numbers while keeping "
        "text left-aligned for fast visual scanning."
    ),
    "time_complexity": "O(R * C) for R rows and C columns",
    "space_complexity": "O(R * C) for stringified cell matrix and output lines",
    "applications": [
        "Benchmark summaries printed in CLI tools and CI logs",
        "Automated README and release-note Markdown tables",
        "Database query inspection in terminal scripts",
    ],
    "limitations": [
        "Embedded newlines and wide Unicode East-Asian glyphs break simple len() padding.",
        "Pipe characters '|' inside Markdown cells are escaped automatically.",
    ],
    "example_input": "headers=['Task', 'Ms', 'Status'], rows=[['build', 120, 'ok']]",
    "example_output": "aligned ASCII box table and Markdown pipe table",
}


def _compute_layout(
    headers: Sequence[str],
    rows: Sequence[Sequence[object]],
) -> tuple[list[list[str]], list[int], list[bool]]:
    cols = len(headers)
    str_rows = [[str(cell) for cell in row] for row in rows]
    for row in str_rows:
        if len(row) != cols:
            raise ValueError(f"row length {len(row)} does not match header count {cols}")
    widths = [
        max([len(headers[c]), *(len(r[c]) for r in str_rows)])
        for c in range(cols)
    ]
    right_align = [
        bool(rows) and all(isinstance(r[c], (int, float)) and not isinstance(r[c], bool) for r in rows)
        for c in range(cols)
    ]
    return str_rows, widths, right_align


def _pad(text: str, width: int, right: bool) -> str:
    return text.rjust(width) if right else text.ljust(width)


def format_ascii_table(headers: Sequence[str], rows: Sequence[Sequence[object]]) -> str:
    """Format rows as a bordered ASCII table."""
    str_rows, widths, right_align = _compute_layout(headers, rows)
    border = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
    header_line = "| " + " | ".join(h.ljust(w) for h, w in zip(headers, widths, strict=True)) + " |"
    body = [
        "| " + " | ".join(_pad(c, w, r) for c, w, r in zip(row, widths, right_align, strict=True)) + " |"
        for row in str_rows
    ]
    return "\n".join([border, header_line, border, *body, border])


def _escape_md(text: str) -> str:
    return text.replace("|", "\\|")


def format_markdown_table(headers: Sequence[str], rows: Sequence[Sequence[object]]) -> str:
    """Format rows as a GitHub-Flavored Markdown table."""
    str_rows, widths, right_align = _compute_layout(headers, rows)
    head_cells = [_escape_md(h).ljust(w) for h, w in zip(headers, widths, strict=True)]
    sep_cells = [("-" * max(w - 1, 2) + ":") if r else ("-" * max(w, 3)) for w, r in zip(widths, right_align, strict=True)]
    lines = [
        "| " + " | ".join(head_cells) + " |",
        "| " + " | ".join(sep_cells) + " |",
    ]
    for row in str_rows:
        cells = [_pad(_escape_md(c), w, r) for c, w, r in zip(row, widths, right_align, strict=True)]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def run_experiment() -> dict:
    headers = ["Stage", "DurationMs", "Status"]
    rows = [["fetch", 12, "ok"], ["build", 145, "ok"], ["test", 89, "ok"]]
    ascii_tbl = format_ascii_table(headers, rows)
    md_tbl = format_markdown_table(headers, rows)
    return build_result(
        task_id="AU-027",
        title=str(EXPERIMENT_META["title"]),
        parameters={"columns": len(headers), "rows": len(rows)},
        metrics={
            "ascii_lines": ascii_tbl.splitlines(),
            "markdown_lines": md_tbl.splitlines(),
            "numeric_col_right_aligned": "---:" in md_tbl,
        },
        observations=[
            "Computed column widths dynamically across headers and stringified cell values.",
            "Right-aligned the numeric DurationMs column in both ASCII and Markdown formats.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
