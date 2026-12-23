"""Unified diff patch generator and summary stats using difflib."""

from __future__ import annotations

import difflib

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-026",
    "title": "Unified Diff Patch Generator",
    "category": "automation",
    "problem_statement": (
        "Generate readable standard unified diff patches between two text revisions and "
        "quantify exact added, removed, and hunk counts for review automation."
    ),
    "explanation": (
        "difflib.unified_diff computes line-level edits with configurable context lines "
        "and emits git/patch-compatible headers. Counting '@@' hunks and '+'/'-' edit "
        "lines summarizes change magnitude programmatically."
    ),
    "time_complexity": "O(N * M) worst case; typically near-linear on similar files",
    "space_complexity": "O(N + M) for line sequences and emitted patch text",
    "applications": [
        "Dry-run config migration previews in CLI tools",
        "Automated changelog or PR review summaries",
        "Golden-file snapshot failure diagnostics in tests",
    ],
    "limitations": [
        "Line-based diffs do not detect moved blocks or intra-line token changes.",
        "Large binary files are unsupported and should be skipped before diffing.",
    ],
    "example_input": "old config (3 lines) vs new config (4 lines)",
    "example_output": "unified diff string, added=2, removed=1, hunks=1",
}


def generate_unified_patch(
    old_text: str,
    new_text: str,
    *,
    fromfile: str = "before",
    tofile: str = "after",
    context_lines: int = 3,
) -> dict[str, object]:
    """Produce a unified diff string plus line-change statistics."""
    old_lines = old_text.splitlines(keepends=True)
    new_lines = new_text.splitlines(keepends=True)
    diff_lines = list(
        difflib.unified_diff(
            old_lines,
            new_lines,
            fromfile=fromfile,
            tofile=tofile,
            n=context_lines,
        )
    )
    added = sum(1 for line in diff_lines if line.startswith("+") and not line.startswith("+++"))
    removed = sum(1 for line in diff_lines if line.startswith("-") and not line.startswith("---"))
    hunks = sum(1 for line in diff_lines if line.startswith("@@"))
    return {
        "patch": "".join(diff_lines),
        "added_lines": added,
        "removed_lines": removed,
        "hunk_count": hunks,
        "identical": not diff_lines,
    }


def run_experiment() -> dict:
    before = "host = localhost\nport = 8000\ndebug = true\n"
    after = "host = 0.0.0.0\nport = 8000\ndebug = true\nworkers = 4\n"
    result = generate_unified_patch(before, after, fromfile="a/app.ini", tofile="b/app.ini")
    return build_result(
        task_id="AU-026",
        title=str(EXPERIMENT_META["title"]),
        parameters={"context_lines": 3},
        metrics={
            "added_lines": result["added_lines"],
            "removed_lines": result["removed_lines"],
            "hunk_count": result["hunk_count"],
            "identical": result["identical"],
            "patch_lines": str(result["patch"]).splitlines(),
        },
        observations=[
            "difflib emitted a standard unified patch compatible with patch/git review tools.",
            "Line stats accurately distinguished edit lines from '+++'/'---' file headers.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
