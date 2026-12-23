"""Safely sync verified lab metrics between marker comments in README.md."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from lab.config import HISTORY_PATH, README_PATH, REGISTRY_PATH, atomic_write_text
from lab.history import load_history, summarize_history
from lab.registry import load_registry

START_MARKER = "<!-- LAB_STATUS_START -->"
END_MARKER = "<!-- LAB_STATUS_END -->"


def render_readme_status_block(
    registry_path: Path = REGISTRY_PATH,
    history_path: Path = HISTORY_PATH,
) -> str:
    _, tasks = load_registry(registry_path)
    records = load_history(history_path)
    summary = summarize_history(records)

    completed = sum(1 for t in tasks if t.status == "completed")
    pending = sum(1 for t in tasks if t.status == "pending")
    failed = sum(1 for t in tasks if t.status == "failed")
    updated_date = datetime.now(UTC).strftime("%Y-%m-%d")

    return "\n".join(
        [
            START_MARKER,
            f"| Metric | Measured Value |",
            "| --- | ---: |",
            f"| Total Registered Experiments | {len(tasks)} |",
            f"| Registry Completed | {completed} |",
            f"| Registry Pending | {pending} |",
            f"| Registry Failed | {failed} |",
            f"| Recorded Executions | {summary['total_runs']} |",
            f"| Successful Runs | {summary['successful_runs']} |",
            f"| Failed Runs | {summary['failed_runs']} |",
            f"| Tests Passed (Executed Runs) | {summary['total_tests_passed']} |",
            f"| Last Synced (UTC) | `{updated_date}` |",
            END_MARKER,
        ]
    )


def sync_readme(
    readme_path: Path = README_PATH,
    registry_path: Path = REGISTRY_PATH,
    history_path: Path = HISTORY_PATH,
) -> bool:
    """Update README status block only if markers exist and content changed."""
    if not readme_path.exists():
        return False
    original = readme_path.read_text(encoding="utf-8")
    if START_MARKER not in original or END_MARKER not in original:
        return False
    before, remainder = original.split(START_MARKER, 1)
    _, after = remainder.split(END_MARKER, 1)
    replacement = render_readme_status_block(registry_path=registry_path, history_path=history_path)
    updated = f"{before}{replacement}{after}"
    if updated == original:
        return False
    atomic_write_text(readme_path, updated)
    return True
