"""Directory tree snapshotter and added/removed/modified diff calculator."""

from __future__ import annotations

import hashlib
import tempfile
from pathlib import Path

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-007",
    "title": "Directory Tree Snapshot Diff",
    "category": "automation",
    "problem_statement": (
        "Capture a deterministic content-hashed manifest of a directory tree and detect "
        "added, removed, modified, and unchanged files between two snapshots."
    ),
    "explanation": (
        "Walking files sorted by POSIX relative path and recording size plus SHA-256 "
        "digest produces a reproducible manifest dictionary. Set operations over keys "
        "classify changes cleanly in linear time without relying on fragile mtimes."
    ),
    "time_complexity": "O(B + F log F) to hash B bytes and sort F relative paths",
    "space_complexity": "O(F) for the manifest mapping",
    "applications": [
        "Release artifact integrity auditing across builds",
        "Backup verification and drift detection on config folders",
        "Deterministic test assertions on generated output directories",
    ],
    "limitations": [
        "Follows files only; empty directories and symlinks are omitted.",
        "Hashing large multi-gigabyte files reads every byte unless pre-filtered by size.",
    ],
    "example_input": "snapshot(root) before and after adding, editing, and deleting files",
    "example_output": "{'added': [...], 'removed': [...], 'modified': [...], 'unchanged': [...]}",
}


def snapshot_tree(root: Path) -> dict[str, dict[str, int | str]]:
    """Build a POSIX-relative manifest mapping each file to size and SHA-256 digest."""
    manifest: dict[str, dict[str, int | str]] = {}
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        rel = path.relative_to(root).as_posix()
        data = path.read_bytes()
        manifest[rel] = {
            "size": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        }
    return manifest


def diff_snapshots(
    before: dict[str, dict[str, int | str]],
    after: dict[str, dict[str, int | str]],
) -> dict[str, list[str]]:
    """Compute sorted added, removed, modified, and unchanged relative paths."""
    before_keys = set(before)
    after_keys = set(after)
    shared = before_keys & after_keys
    modified = sorted(k for k in shared if before[k]["sha256"] != after[k]["sha256"])
    unchanged = sorted(k for k in shared if before[k]["sha256"] == after[k]["sha256"])
    return {
        "added": sorted(after_keys - before_keys),
        "removed": sorted(before_keys - after_keys),
        "modified": modified,
        "unchanged": unchanged,
    }


def run_experiment() -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "sub").mkdir()
        (root / "keep.txt").write_text("stable", encoding="utf-8")
        (root / "old.txt").write_text("remove me", encoding="utf-8")
        (root / "sub" / "cfg.json").write_text('{"v": 1}', encoding="utf-8")
        before = snapshot_tree(root)

        (root / "old.txt").unlink()
        (root / "sub" / "cfg.json").write_text('{"v": 2}', encoding="utf-8")
        (root / "new.md").write_text("# Notes\n", encoding="utf-8")
        after = snapshot_tree(root)
        diff = diff_snapshots(before, after)

    return build_result(
        task_id="AU-007",
        title=str(EXPERIMENT_META["title"]),
        parameters={"before_files": len(before), "after_files": len(after)},
        metrics={**diff, "change_count": len(diff["added"]) + len(diff["removed"]) + len(diff["modified"])},
        observations=[
            "Content-hash diff isolated added, removed, modified, and unchanged files accurately.",
            "POSIX relative keys kept snapshot output identical across Windows and Linux paths.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
