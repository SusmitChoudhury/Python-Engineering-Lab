"""Canonical path traversal defense suite for untrusted relative paths."""

from __future__ import annotations

import os
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import unquote

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-011",
    "title": "Path Traversal Sanitizer",
    "category": "security_cryptography",
    "problem_statement": (
        "Validate untrusted user file paths against an allowed base directory to block "
        "dot-dot traversal, URL-encoded escapes, null bytes, backslashes, and absolute paths."
    ),
    "explanation": (
        "Iteratively decodes percent-encoding to stop double-encoding tricks, rejects null "
        "bytes and Windows drive prefixes, normalizes separators, resolves the candidate "
        "against the canonical root, and checks Path.is_relative_to(root)."
    ),
    "time_complexity": "O(n) over path string length",
    "space_complexity": "O(n) normalized path object",
    "applications": [
        "Static file servers and artifact download endpoints",
        "Zip-slip archive extraction guards",
        "Plugin and template loader sandboxing",
    ],
    "limitations": [
        "Lexical checks on non-existent files cannot catch TOCTOU symlink swaps on disk.",
        "Always open validated files with OS-level no-follow flags in production.",
    ],
    "example_input": "safe_join('/srv/assets', '../../etc/passwd')",
    "example_output": "raises ValueError('Path traversal detected')",
}


def sanitize_relative_path(base_dir: Path, untrusted: str) -> Path:
    """Resolve untrusted relative path strictly inside base_dir or raise ValueError."""
    decoded = untrusted
    for _ in range(3):
        nxt = unquote(decoded)
        if nxt == decoded:
            break
        decoded = nxt
    if "\x00" in decoded:
        raise ValueError("Null byte in path")
    normalized = decoded.replace("\\", "/").strip()
    if not normalized or normalized.startswith("/") or (len(normalized) >= 2 and normalized[1] == ":"):
        raise ValueError(f"Absolute or empty path rejected: {untrusted!r}")

    pure = PurePosixPath(normalized)
    if ".." in pure.parts:
        raise ValueError(f"Parent traversal rejected: {untrusted!r}")

    root = base_dir.resolve()
    candidate = (root / Path(*pure.parts)).resolve()
    if not candidate.is_relative_to(root):
        raise ValueError(f"Escapes base directory: {untrusted!r}")
    return candidate


def run_experiment() -> dict[str, Any]:
    base = Path(os.path.abspath("sandbox_root"))
    probes = [
        "reports/2026/summary.json",
        "../../etc/passwd",
        "%2e%2e/%2e%2e/secret.env",
        "sub/../../escape.txt",
        "/etc/shadow",
        "good.txt\x00.png",
        "C:\\Windows\\System32\\cmd.exe",
        "a\\..\\..\\b",
    ]
    outcomes: dict[str, str] = {}
    blocked = 0
    for probe in probes:
        try:
            sanitize_relative_path(base, probe)
            outcomes[probe] = "allowed"
        except ValueError:
            outcomes[probe] = "blocked"
            blocked += 1
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"probe_count": len(probes)},
        metrics={
            "allowed_count": len(probes) - blocked,
            "blocked_count": blocked,
            "outcomes": outcomes,
        },
        observations=[
            "The single benign relative path was resolved strictly under sandbox_root.",
            "All 7 traversal, double-encoded, absolute, drive-letter, and null-byte probes were blocked.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
