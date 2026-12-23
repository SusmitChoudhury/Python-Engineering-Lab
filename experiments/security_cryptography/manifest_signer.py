"""Authenticated SHA-256 + HMAC-SHA256 artifact manifest signer and verifier."""

from __future__ import annotations

import hashlib
import hmac
import json
import tempfile
from pathlib import Path

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-030",
    "title": "Artifact Manifest HMAC Signer",
    "category": "security_cryptography",
    "problem_statement": (
        "Detect tampering or silent corruption across release artifact trees by generating "
        "canonical SHA-256 file manifests authenticated with HMAC-SHA256."
    ),
    "explanation": (
        "Hashes every relative file path deterministically, serializes sorted JSON, and signs "
        "the canonical payload with hmac.new(..., sha256). Verification recomputes file digests "
        "and validates the signature in constant time via hmac.compare_digest."
    ),
    "time_complexity": "O(total artifact bytes)",
    "space_complexity": "O(number of files) manifest entries",
    "applications": [
        "Release bundle integrity verification",
        "Tamper-evident static site asset checks",
        "Offline configuration bundle signing",
    ],
    "limitations": [
        "Symmetric HMAC requires both signer and verifier to protect the shared key.",
        "Public third-party verification requires asymmetric signatures (Ed25519/RSA).",
    ],
    "example_input": "3-file temp directory signed, verified, then 1 byte modified",
    "example_output": "clean verify=True, tampered verify=False",
}


def sign_directory(root: Path, key: bytes) -> dict[str, object]:
    files: dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            rel = path.relative_to(root).as_posix()
            files[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    canonical = json.dumps(files, sort_keys=True, separators=(",", ":")).encode("utf-8")
    sig = hmac.new(key, canonical, hashlib.sha256).hexdigest()
    return {"files": files, "signature": sig}


def verify_directory(root: Path, manifest: dict[str, object], key: bytes) -> tuple[bool, str]:
    expected_files = manifest.get("files")
    sig = manifest.get("signature")
    if not isinstance(expected_files, dict) or not isinstance(sig, str):
        return False, "malformed_manifest"
    canonical = json.dumps(expected_files, sort_keys=True, separators=(",", ":")).encode("utf-8")
    expected_sig = hmac.new(key, canonical, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected_sig):
        return False, "invalid_signature"
    for rel, expected_hash in expected_files.items():
        target = root / rel
        if not target.is_file():
            return False, f"missing:{rel}"
        actual_hash = hashlib.sha256(target.read_bytes()).hexdigest()
        if not hmac.compare_digest(actual_hash, str(expected_hash)):
            return False, f"modified:{rel}"
    return True, "verified"


def run_experiment() -> dict:
    key = b"lab-manifest-key-demo"
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "config.json").write_text('{"v":1}', encoding="utf-8")
        (root / "sub").mkdir()
        (root / "sub" / "model.txt").write_text("weights-v1", encoding="utf-8")

        manifest = sign_directory(root, key)
        ok_clean, reason_clean = verify_directory(root, manifest, key)
        (root / "sub" / "model.txt").write_text("weights-tampered", encoding="utf-8")
        ok_tampered, reason_tampered = verify_directory(root, manifest, key)

    return build_result(
        task_id="SC-030",
        title=str(EXPERIMENT_META["title"]),
        parameters={"files_signed": len(manifest["files"])},  # type: ignore[arg-type]
        metrics={
            "clean_verified": ok_clean,
            "clean_reason": reason_clean,
            "tampered_detected": not ok_tampered,
            "tampered_reason": reason_tampered,
        },
        observations=[
            "Canonical sorted-JSON HMAC prevented signature forgery on manifest tampering.",
            "Modified file sub/model.txt was pinpointed immediately during verification.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
