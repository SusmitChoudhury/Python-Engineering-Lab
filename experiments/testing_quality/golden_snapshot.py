"""Golden-file text and canonical JSON snapshot comparator."""

from __future__ import annotations

import difflib
import json
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-003",
    "title": "Golden Snapshot",
    "category": "testing_quality",
    "problem_statement": (
        "Compare actual text or JSON outputs against stored golden baselines with "
        "deterministic canonicalization and compact unified diffs."
    ),
    "explanation": (
        "Snapshot tests lock complex serialized structures without dozens of brittle "
        "field assertions. Canonicalizing JSON keys and normalizing line endings eliminates "
        "spurious whitespace or key-order churn while surfacing real semantic diffs."
    ),
    "time_complexity": "O(n + m) for diffing n and m lines",
    "space_complexity": "O(n + m) for normalized buffers",
    "applications": [
        "Verifying CLI help text, reports, and generated markdown",
        "Locking API response payloads across refactors",
        "Detecting compiler or serializer output drift",
    ],
    "limitations": [
        "Volatile fields such as timestamps must be masked before comparison.",
        "Large snapshots can obscure intent when updated blindly.",
    ],
    "example_input": "Golden JSON snapshot vs candidate with changed metric field",
    "example_output": "Match boolean, canonical strings, and unified diff lines",
}


def canonicalize_json(data: Any, *, ignore_keys: set[str] | None = None) -> str:
    """Serialize JSON deterministically with sorted keys and optional masked keys."""
    skip = ignore_keys or set()

    def _strip(obj: Any) -> Any:
        if isinstance(obj, dict):
            return {k: _strip(v) for k, v in obj.items() if k not in skip}
        if isinstance(obj, list):
            return [_strip(item) for item in obj]
        return obj

    return json.dumps(_strip(data), indent=2, sort_keys=True) + "\n"


def normalize_text(text: str) -> str:
    """Normalize CRLF line endings and trailing spaces per line."""
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").split("\n")]
    return "\n".join(lines).strip() + "\n"


def compare_snapshot(
    expected: str,
    actual: str,
    *,
    name: str = "snapshot",
    update: bool = False,
) -> dict[str, Any]:
    """Compare normalized text snapshots and return unified diff if mismatched."""
    norm_exp = normalize_text(expected)
    norm_act = normalize_text(actual)
    matched = norm_exp == norm_act
    diff_lines = (
        []
        if matched
        else list(
            difflib.unified_diff(
                norm_exp.splitlines(),
                norm_act.splitlines(),
                fromfile=f"{name}.golden",
                tofile=f"{name}.actual",
                lineterm="",
            )
        )
    )
    return {
        "name": name,
        "matched": matched,
        "updated": update and not matched,
        "stored": norm_act if update else norm_exp,
        "diff": diff_lines,
    }


def run_experiment() -> dict:
    golden = {"service": "billing", "version": 2, "items": [1, 2, 3], "ts": "2026-01-01"}
    reordered = {"ts": "2026-12-23", "items": [1, 2, 3], "version": 2, "service": "billing"}
    drifted = {"ts": "2026-12-23", "items": [1, 2, 4], "version": 2, "service": "billing"}

    same = compare_snapshot(
        canonicalize_json(golden, ignore_keys={"ts"}),
        canonicalize_json(reordered, ignore_keys={"ts"}),
        name="reordered",
    )
    changed = compare_snapshot(
        canonicalize_json(golden, ignore_keys={"ts"}),
        canonicalize_json(drifted, ignore_keys={"ts"}),
        name="drifted",
    )
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"ignored_keys": ["ts"]},
        metrics={
            "reordered_matched": same["matched"],
            "drifted_matched": changed["matched"],
            "diff_line_count": len(changed["diff"]),
        },
        observations=[
            "Canonical key sorting and timestamp masking prevented false positives on reordered JSON.",
            f"Semantic item drift produced a compact {len(changed['diff'])}-line unified diff.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
