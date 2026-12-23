"""Dry-run safe regex batch file renamer with collision detection."""

from __future__ import annotations

import re
import tempfile
from pathlib import Path

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-013",
    "title": "Safe Regex Batch File Renamer",
    "category": "automation",
    "problem_statement": (
        "Rename matching filenames using regular expressions while defaulting to dry-run "
        "preview and blocking target collisions or directory escapes before any write."
    ),
    "explanation": (
        "Planning computes every (source, target) pair in memory first, rejects duplicate "
        "destination names or pre-existing uninvolved targets, and only invokes Path.rename "
        "when apply=True."
    ),
    "time_complexity": "O(F log F) to sort and validate F directory entries",
    "space_complexity": "O(F) for rename plan pairs and collision sets",
    "applications": [
        "Standardizing dataset, log, and media filenames",
        "Automated migration scripts replacing legacy naming prefixes",
        "CI artifact normalization prior to packaging",
    ],
    "limitations": [
        "Handles single-directory flat renames; nested moves are rejected for safety.",
        "Case-insensitive filesystems (Windows/macOS) can collide on casing-only changes.",
    ],
    "example_input": "pattern=r'^img_(\\d+)\\.txt$', replacement=r'frame_\\1.txt'",
    "example_output": "planned=[('img_01.txt', 'frame_01.txt'), ...]; collisions raise ValueError",
}


def plan_renames(root: Path, pattern: str, replacement: str) -> list[tuple[Path, Path]]:
    """Compute validated (source, target) rename pairs without modifying disk."""
    regex = re.compile(pattern)
    plan: list[tuple[Path, Path]] = []
    targets: set[Path] = set()
    sources: set[Path] = set()

    for path in sorted(p for p in root.iterdir() if p.is_file()):
        new_name = regex.sub(replacement, path.name)
        if new_name == path.name:
            continue
        if "/" in new_name or "\\" in new_name or new_name in {"", ".", ".."}:
            raise ValueError(f"unsafe target filename: '{new_name}'")
        target = root / new_name
        if target in targets:
            raise ValueError(f"duplicate target collision: '{new_name}'")
        targets.add(target)
        sources.add(path)
        plan.append((path, target))

    for _, target in plan:
        if target.exists() and target not in sources:
            raise ValueError(f"target already exists: '{target.name}'")
    return plan


def execute_renames(
    root: Path,
    pattern: str,
    replacement: str,
    *,
    apply: bool = False,
) -> list[tuple[str, str]]:
    """Preview or apply regex renames safely."""
    plan = plan_renames(root, pattern, replacement)
    if apply:
        for src, dst in plan:
            src.rename(dst)
    return [(src.name, dst.name) for src, dst in plan]


def run_experiment() -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name in ("img_01.txt", "img_02.txt", "notes.md"):
            (root / name).write_text(name, encoding="utf-8")
        preview = execute_renames(root, r"^img_(\d+)\.txt$", r"frame_\1.txt", apply=False)
        untouched = (root / "img_01.txt").exists()
        applied = execute_renames(root, r"^img_(\d+)\.txt$", r"frame_\1.txt", apply=True)
        final_files = sorted(p.name for p in root.iterdir())
    return build_result(
        task_id="AU-013",
        title=str(EXPERIMENT_META["title"]),
        parameters={"pattern": r"^img_(\d+)\.txt$", "replacement": r"frame_\1.txt"},
        metrics={
            "preview_pairs": [list(p) for p in preview],
            "dry_run_left_files_untouched": untouched,
            "applied_count": len(applied),
            "final_files": final_files,
        },
        observations=[
            "Dry-run preview enumerated rename pairs while leaving source files untouched.",
            "Collision and unsafe-target checks run before any filesystem mutation occurs.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
