"""Zip and tar.gz archive creation, SHA-256 manifest embedding, and integrity checks."""

from __future__ import annotations

import hashlib
import io
import json
import tarfile
import tempfile
import zipfile
from pathlib import Path

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-015",
    "title": "Zip/Tar Archive Manifest and CRC Check",
    "category": "automation",
    "problem_statement": (
        "Package project files into compressed zip or tar.gz archives with an embedded "
        "SHA-256 manifest and verify CRC checksums plus cryptographic file digests."
    ),
    "explanation": (
        "zipfile writes deflated members with CRC-32 checksums and tarfile writes "
        "gzip-compressed POSIX archives. Embedding manifest.json with SHA-256 digests "
        "lets verifiers detect silent corruption or unexpected extra members."
    ),
    "time_complexity": "O(B) in total archived byte count B",
    "space_complexity": "O(F) for manifest metadata covering F files",
    "applications": [
        "Build artifact bundling and release verification",
        "Backup archive self-checks prior to pruning older copies",
        "Portable data snapshot exports with embedded provenance",
    ],
    "limitations": [
        "Does not verify external digital signatures (e.g. GPG/cosign).",
        "Archive timestamps vary unless pinned manually for bit-for-bit reproducibility.",
    ],
    "example_input": "directory with report.txt and config.json",
    "example_output": "zip and tar.gz archives verified with valid=True and zero mismatches",
}

MANIFEST_NAME = "manifest.json"


def _collect_files(source_dir: Path) -> list[tuple[str, bytes, str]]:
    items: list[tuple[str, bytes, str]] = []
    for path in sorted(p for p in source_dir.rglob("*") if p.is_file()):
        rel = path.relative_to(source_dir).as_posix()
        data = path.read_bytes()
        items.append((rel, data, hashlib.sha256(data).hexdigest()))
    return items


def build_archive(source_dir: Path, archive_path: Path) -> dict[str, str]:
    """Create a zip archive from source_dir with an embedded SHA-256 manifest."""
    entries = _collect_files(source_dir)
    manifest = {rel: digest for rel, _, digest in entries}
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel, data, _ in entries:
            zf.writestr(rel, data)
        zf.writestr(MANIFEST_NAME, json.dumps(manifest, sort_keys=True, indent=2))
    return manifest


def build_tar_archive(source_dir: Path, archive_path: Path) -> dict[str, str]:
    """Create a tar.gz archive from source_dir with an embedded SHA-256 manifest."""
    entries = _collect_files(source_dir)
    manifest = {rel: digest for rel, _, digest in entries}
    manifest_bytes = json.dumps(manifest, sort_keys=True, indent=2).encode("utf-8")
    with tarfile.open(archive_path, "w:gz") as tf:
        for rel, data, _ in entries:
            info = tarfile.TarInfo(name=rel)
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))
        m_info = tarfile.TarInfo(name=MANIFEST_NAME)
        m_info.size = len(manifest_bytes)
        tf.addfile(m_info, io.BytesIO(manifest_bytes))
    return manifest


def _check_manifest(manifest: dict[str, str], files: dict[str, bytes]) -> list[str]:
    mismatches: list[str] = []
    for rel, expected in sorted(manifest.items()):
        if rel not in files:
            mismatches.append(f"missing:{rel}")
        elif hashlib.sha256(files[rel]).hexdigest() != expected:
            mismatches.append(f"digest:{rel}")
    extra = sorted(set(files) - set(manifest))
    mismatches.extend(f"unexpected:{name}" for name in extra)
    return mismatches


def verify_archive(archive_path: Path) -> dict[str, object]:
    """Run zip CRC testzip() and validate every member against manifest.json."""
    with zipfile.ZipFile(archive_path, "r") as zf:
        bad_crc = zf.testzip()
        names = set(zf.namelist())
        if MANIFEST_NAME not in names:
            return {"valid": False, "bad_crc_member": bad_crc, "mismatches": ["missing manifest.json"]}
        manifest: dict[str, str] = json.loads(zf.read(MANIFEST_NAME).decode("utf-8"))
        files = {name: zf.read(name) for name in names if name != MANIFEST_NAME}
    mismatches = _check_manifest(manifest, files)
    return {
        "valid": bad_crc is None and not mismatches,
        "bad_crc_member": bad_crc,
        "verified_files": len(manifest),
        "mismatches": mismatches,
    }


def verify_tar_archive(archive_path: Path) -> dict[str, object]:
    """Validate every tar.gz member against its embedded manifest.json."""
    with tarfile.open(archive_path, "r:gz") as tf:
        files: dict[str, bytes] = {}
        manifest_bytes: bytes | None = None
        for member in tf.getmembers():
            extracted = tf.extractfile(member)
            if extracted is None:
                continue
            data = extracted.read()
            if member.name == MANIFEST_NAME:
                manifest_bytes = data
            else:
                files[member.name] = data
    if manifest_bytes is None:
        return {"valid": False, "mismatches": ["missing manifest.json"]}
    manifest: dict[str, str] = json.loads(manifest_bytes.decode("utf-8"))
    mismatches = _check_manifest(manifest, files)
    return {"valid": not mismatches, "verified_files": len(manifest), "mismatches": mismatches}


def run_experiment() -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        src = root / "payload"
        src.mkdir()
        (src / "report.txt").write_text("all systems green\n", encoding="utf-8")
        (src / "config.json").write_text('{"mode":"auto"}\n', encoding="utf-8")
        zip_path = root / "bundle.zip"
        tar_path = root / "bundle.tar.gz"
        manifest = build_archive(src, zip_path)
        build_tar_archive(src, tar_path)
        zip_check = verify_archive(zip_path)
        tar_check = verify_tar_archive(tar_path)
        zip_bytes = zip_path.stat().st_size
        tar_bytes = tar_path.stat().st_size
    return build_result(
        task_id="AU-015",
        title=str(EXPERIMENT_META["title"]),
        parameters={"file_count": len(manifest)},
        metrics={
            "zip_valid": zip_check["valid"],
            "tar_valid": tar_check["valid"],
            "bad_crc_member": zip_check["bad_crc_member"],
            "zip_size_bytes": zip_bytes,
            "tar_size_bytes": tar_bytes,
        },
        observations=[
            "Zip CRC testzip() and SHA-256 manifest checks passed with zero mismatches.",
            "Tar.gz archive matched every embedded SHA-256 digest with no unexpected members.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
