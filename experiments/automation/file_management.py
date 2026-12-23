"""Safe file management: SHA-256 deduplication, extension indexing, and safe path guards."""

from __future__ import annotations

import hashlib
import tempfile
from collections import defaultdict
from pathlib import Path

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-001",
    "title": "File Management & Duplicate Detection",
    "category": "automation",
    "problem_statement": (
        "Inventory directory trees safely without path traversal risks, compute streaming "
        "SHA-256 digests, and identify exact duplicate files using size-first pre-filtering."
    ),
    "explanation": (
        "Grouping files by byte size first avoids reading unique-sized files entirely. "
        "Only size-colliding candidates are hashed in 64 KiB chunks so arbitrarily large "
        "files keep memory usage bounded."
    ),
    "time_complexity": "O(N) stat scan; O(total bytes of size-colliding files) for hashing",
    "space_complexity": "O(N) metadata index; O(64 KiB) read buffer",
    "applications": [
        "Build artifact deduplication & cleanup jobs",
        "Integrity verification manifests for archives",
        "Automated workspace asset organization",
    ],
    "limitations": [
        "Does not follow symlinks by default to avoid infinite directory cycles.",
        "Detects byte-identical duplicates only, not perceptual/semantic similarity.",
    ],
    "example_input": "temp tree with 5 files (2 byte-identical pairs + 1 unique)",
    "example_output": "duplicate_groups=2, wasted_bytes computed accurately",
}


def sha256_file(path: Path, chunk_size: int = 65_536) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def safe_join(root: Path, relative: str) -> Path:
    resolved_root = root.resolve()
    target = (resolved_root / relative).resolve()
    if target != resolved_root and resolved_root not in target.parents:
        raise ValueError(f"Unsafe path escapes root: {relative!r}")
    return target


def find_duplicates(directory: Path) -> dict[str, list[Path]]:
    by_size: dict[int, list[Path]] = defaultdict(list)
    for item in sorted(directory.rglob("*")):
        if item.is_file() and not item.is_symlink():
            by_size[item.stat().st_size].append(item)

    duplicates: dict[str, list[Path]] = {}
    for _size, candidates in by_size.items():
        if len(candidates) < 2:
            continue
        by_hash: dict[str, list[Path]] = defaultdict(list)
        for path in candidates:
            by_hash[sha256_file(path)].append(path)
        for digest, group in by_hash.items():
            if len(group) > 1:
                duplicates[digest] = group
    return duplicates


def index_by_extension(directory: Path) -> dict[str, int]:
    counts: dict[str, int] = defaultdict(int)
    for item in directory.rglob("*"):
        if item.is_file() and not item.is_symlink():
            ext = item.suffix.lower() or "<no_ext>"
            counts[ext] += 1
    return dict(sorted(counts.items()))


def run_experiment() -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "a.txt").write_bytes(b"lab-content-alpha" * 50)
        (root / "copy").mkdir()
        (root / "copy" / "a_dup.txt").write_bytes(b"lab-content-alpha" * 50)
        (root / "b.csv").write_bytes(b"id,val\n1,10\n2,20\n")
        (root / "c.csv").write_bytes(b"id,val\n1,10\n2,20\n")
        (root / "unique.json").write_bytes(b'{"ok": true}')

        dups = find_duplicates(root)
        ext_index = index_by_extension(root)
        wasted = sum(group[0].stat().st_size * (len(group) - 1) for group in dups.values())

    return build_result(
        task_id="AU-001",
        title=EXPERIMENT_META["title"],
        parameters={"files_scanned": sum(ext_index.values()), "chunk_bytes": 65_536},
        metrics={
            "duplicate_groups": len(dups),
            "reclaimable_bytes": wasted,
            "extension_counts": ext_index,
        },
        observations=[
            "Size-first bucketing avoided hashing unique-sized JSON file completely.",
            f"Identified {len(dups)} exact duplicate groups accounting for {wasted} reclaimable bytes.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
