"""Unified diff hunk parser and per-file +/- line change summarizer."""

from __future__ import annotations

import difflib

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-031",
    "title": "Unified Diff Hunk Formatter & Stats",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Generate standard unified diff patches and parse hunk headers (`@@ -a,b +c,d @@`) "
        "to compute exact line additions, deletions, and touched hunks."
    ),
    "explanation": (
        "Uses difflib.unified_diff to compute minimal line diffs and parses only real "
        "body +/- lines (excluding `---`/`+++` file headers) to provide accurate change stats."
    ),
    "time_complexity": "O(N * M) worst-case Myers/Ratcliff diff",
    "space_complexity": "O(N + M)",
    "applications": [
        "Automated PR diff summaries",
        "Code review size-budget gates",
        "Patch inspection and audit tooling",
    ],
    "limitations": [
        "Line-level diffing does not detect intra-line word changes.",
        "Binary files must be filtered before invoking text diff.",
    ],
    "example_input": "5-line config file with 1 changed line and 1 added line",
    "example_output": "additions=2, deletions=1, hunks=1",
}


def summarize_diff(old_text: str, new_text: str, *, filename: str = "config.py") -> dict[str, object]:
    diff_lines = list(
        difflib.unified_diff(
            old_text.splitlines(),
            new_text.splitlines(),
            fromfile=f"a/{filename}",
            tofile=f"b/{filename}",
            lineterm="",
        )
    )
    hunks = sum(1 for ln in diff_lines if ln.startswith("@@"))
    additions = sum(1 for ln in diff_lines if ln.startswith("+") and not ln.startswith("+++"))
    deletions = sum(1 for ln in diff_lines if ln.startswith("-") and not ln.startswith("---"))
    return {
        "hunks": hunks,
        "additions": additions,
        "deletions": deletions,
        "patch": "\n".join(diff_lines),
    }


def run_experiment() -> dict:
    old_src = "timeout = 60\nretries = 2\nmode = 'safe'\nnotify = False\n"
    new_src = "timeout = 120\nretries = 2\nmode = 'safe'\nnotify = False\nbranch = 'main'\n"
    summary = summarize_diff(old_src, new_src, filename="settings.py")

    return build_result(
        task_id="TN-031",
        title=str(EXPERIMENT_META["title"]),
        parameters={"filename": "settings.py"},
        metrics={
            "hunks": summary["hunks"],
            "additions": summary["additions"],
            "deletions": summary["deletions"],
        },
        observations=[
            f"Unified diff isolated {summary['additions']} additions and {summary['deletions']} deletion in {summary['hunks']} hunk.",
            "Header prefixes ('+++', '---') were excluded from body change counts.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
