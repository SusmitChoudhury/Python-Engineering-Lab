"""Retention-policy backup rotation and dry-run pruner."""

from __future__ import annotations

import tempfile
from pathlib import Path

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-029",
    "title": "Retention-Policy Backup Pruner",
    "category": "automation",
    "problem_statement": (
        "Keep the most recent N timestamped backup files per prefix while pruning older "
        "snapshots safely with dry-run preview before deleting anything from disk."
    ),
    "explanation": (
        "Matching backup files are sorted newest-first by filename/timestamp order. "
        "The top keep_latest entries stay preserved; remaining entries form the prune "
        "list and are unlinked only when apply=True."
    ),
    "time_complexity": "O(F log F) to sort F matching backup files",
    "space_complexity": "O(F) for keep and prune lists",
    "applications": [
        "Nightly database dump retention automation",
        "Log archive cleanup on disk-constrained hosts",
        "Artifact cache pruning inside CI runners",
    ],
    "limitations": [
        "Sorting lexicographically assumes ISO-style sortable timestamps in filenames.",
        "Does not implement GFS (daily/weekly/monthly) tiered retention buckets.",
    ],
    "example_input": "5 backup-*.tar files, keep_latest=2, apply=True",
    "example_output": "kept newest 2 backups, pruned oldest 3 backups",
}


def plan_backup_rotation(
    root: Path,
    *,
    pattern: str = "backup-*.bak",
    keep_latest: int = 3,
) -> tuple[list[Path], list[Path]]:
    """Return (keep_paths, prune_paths) ordered newest-first by filename."""
    if keep_latest < 0:
        raise ValueError("keep_latest must be non-negative")
    matches = sorted(
        (p for p in root.glob(pattern) if p.is_file()),
        key=lambda p: p.name,
        reverse=True,
    )
    return matches[:keep_latest], matches[keep_latest:]


def rotate_backups(
    root: Path,
    *,
    pattern: str = "backup-*.bak",
    keep_latest: int = 3,
    apply: bool = False,
) -> dict[str, list[str]]:
    """Preview or apply backup retention pruning."""
    keep, prune = plan_backup_rotation(root, pattern=pattern, keep_latest=keep_latest)
    if apply:
        for path in prune:
            path.unlink(missing_ok=True)
    return {
        "kept": [p.name for p in keep],
        "pruned": [p.name for p in prune],
    }


def run_experiment() -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for day in ("01", "02", "03", "04", "05"):
            (root / f"backup-2026-12-{day}.bak").write_text(day, encoding="utf-8")
        (root / "notes.txt").write_text("do not touch", encoding="utf-8")

        preview = rotate_backups(root, keep_latest=2, apply=False)
        still_present = len(list(root.glob("backup-*.bak")))
        applied = rotate_backups(root, keep_latest=2, apply=True)
        remaining = sorted(p.name for p in root.iterdir())

    return build_result(
        task_id="AU-029",
        title=str(EXPERIMENT_META["title"]),
        parameters={"keep_latest": 2, "pattern": "backup-*.bak"},
        metrics={
            "preview_pruned_count": len(preview["pruned"]),
            "dry_run_file_count": still_present,
            "kept": applied["kept"],
            "pruned": applied["pruned"],
            "remaining_files": remaining,
        },
        observations=[
            "Dry-run reported the 3 oldest snapshots while keeping all 5 backups intact.",
            "Applying rotation deleted only matching expired backups and preserved notes.txt.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
