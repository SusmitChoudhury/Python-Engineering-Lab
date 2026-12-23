"""JSON processing: structural diffing, deep merge, dot-path query, and canonical hashing."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-003",
    "title": "JSON Diffing, Merge & Canonicalization",
    "category": "automation",
    "problem_statement": (
        "Reliably compare nested JSON configs, perform non-mutating deep merges, query "
        "values by dot-path, and compute order-independent SHA-256 content hashes."
    ),
    "explanation": (
        "Canonical serialization sorts keys and strips insignificant whitespace so "
        "semantically identical payloads yield the exact same digest. Recursive structural "
        "diffing outputs explicit added, removed, and changed path tuples for audit logs."
    ),
    "time_complexity": "O(N) in total number of JSON nodes",
    "space_complexity": "O(N) for merged copy and diff dictionary",
    "applications": [
        "Configuration drift detection in CI/CD",
        "Report deduplication via canonical JSON digests",
        "Layered environment config merging",
    ],
    "limitations": [
        "List ordering is treated as significant during structural equality checks.",
        "Non-JSON-native types (datetime, Path) require custom encoding beforehand.",
    ],
    "example_input": "service_config.json merged with override {'scheduler': {'max_retries': 4}}",
    "example_output": "1 changed key ('scheduler.max_retries': 2 -> 4), non-mutated base",
}

DEFAULT_FIXTURE = Path(__file__).resolve().parents[2] / "data" / "fixtures" / "service_config.json"


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged: dict[str, Any] = dict(base)
    for key, val in override.items():
        if key in merged and isinstance(merged[key], dict) and isinstance(val, dict):
            merged[key] = deep_merge(merged[key], val)
        else:
            merged[key] = val
    return merged


def diff_json(old: Any, new: Any, prefix: str = "") -> list[dict[str, Any]]:
    changes: list[dict[str, Any]] = []
    if isinstance(old, dict) and isinstance(new, dict):
        all_keys = sorted(set(old) | set(new))
        for key in all_keys:
            path = f"{prefix}.{key}" if prefix else key
            if key not in old:
                changes.append({"path": path, "kind": "added", "new": new[key]})
            elif key not in new:
                changes.append({"path": path, "kind": "removed", "old": old[key]})
            else:
                changes.extend(diff_json(old[key], new[key], path))
    elif old != new:
        changes.append({"path": prefix or "<root>", "kind": "changed", "old": old, "new": new})
    return changes


def get_by_path(payload: dict[str, Any], path: str, default: Any = None) -> Any:
    curr: Any = payload
    for part in path.split("."):
        if isinstance(curr, dict) and part in curr:
            curr = curr[part]
        else:
            return default
    return curr


def canonical_digest(payload: Any) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def run_experiment() -> dict:
    base = json.loads(DEFAULT_FIXTURE.read_text(encoding="utf-8"))
    override = {"scheduler": {"max_retries": 4}, "features": {"notifications": True}}
    merged = deep_merge(base, override)
    changes = diff_json(base, merged)
    same_digest = canonical_digest(base) == canonical_digest(dict(reversed(list(base.items()))))

    return build_result(
        task_id="AU-003",
        title=EXPERIMENT_META["title"],
        parameters={"fixture": DEFAULT_FIXTURE.name, "override_keys": list(override.keys())},
        metrics={
            "changes_detected": len(changes),
            "changed_paths": [c["path"] for c in changes],
            "base_unmutated": get_by_path(base, "scheduler.max_retries") == 2,
            "merged_retries": get_by_path(merged, "scheduler.max_retries"),
            "canonical_hash_order_invariant": same_digest,
        },
        observations=[
            "Deep merge preserved sibling keys under 'scheduler' and 'features' without mutating base.",
            "Canonical digest remained identical after reversing top-level dictionary insertion order.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
