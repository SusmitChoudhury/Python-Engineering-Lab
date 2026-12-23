"""Multi-version schema fixture compatibility harness with forward migration checks."""

from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-025",
    "title": "Schema Compat Harness",
    "category": "testing_quality",
    "problem_statement": (
        "Verify that archived payload fixtures across schema versions v1..vN migrate "
        "cleanly to the latest version and satisfy all required target invariants."
    ),
    "explanation": (
        "Stored JSON configs and events outlive the code version that wrote them. "
        "Chaining step-wise migrators (v1->v2->v3) and asserting the migrated output "
        "matches the current validator prevents breaking upgrades for existing users."
    ),
    "time_complexity": "O(F * V) for F fixtures across V schema hops",
    "space_complexity": "O(S) per cloned fixture payload",
    "applications": [
        "Backward-compatibility tests for persisted YAML/JSON state files",
        "Event-sourcing upcaster verification during rolling deploys",
        "Preventing dropped or renamed fields from crashing CLI upgrades",
    ],
    "limitations": [
        "Tests structural migrations only, not live database table locks.",
        "Assumes linear version numbering without branch forks.",
    ],
    "example_input": "v1, v2, and v3 user-profile fixtures migrated to schema_version=3",
    "example_output": "Compatibility pass rate and migration hop counts",
}


def migrate_record(
    record: dict[str, Any],
    migrations: dict[int, Callable[[dict[str, Any]], dict[str, Any]]],
    target_version: int,
) -> tuple[dict[str, Any], int]:
    """Apply step-by-step migrators from record['schema_version'] to target_version."""
    current = deepcopy(record)
    ver = int(current.get("schema_version", 1))
    hops = 0
    while ver < target_version:
        if ver not in migrations:
            raise KeyError(f"missing migration step from v{ver}")
        current = migrations[ver](current)
        ver = int(current["schema_version"])
        hops += 1
    return current, hops


def verify_fixture_matrix(
    fixtures: dict[str, dict[str, Any]],
    migrations: dict[int, Callable[[dict[str, Any]], dict[str, Any]]],
    target_version: int,
    validator: Callable[[dict[str, Any]], bool],
) -> dict[str, Any]:
    """Migrate and validate every historical fixture against the latest schema."""
    results: dict[str, dict[str, Any]] = {}
    passed = 0
    for name, payload in fixtures.items():
        try:
            migrated, hops = migrate_record(payload, migrations, target_version)
            ok = migrated.get("schema_version") == target_version and validator(migrated)
            results[name] = {"ok": ok, "hops": hops}
            if ok:
                passed += 1
        except Exception as exc:
            results[name] = {"ok": False, "error": str(exc)}
    return {"total": len(fixtures), "passed": passed, "details": results}


def run_experiment() -> dict:
    def _v1_to_v2(doc: dict[str, Any]) -> dict[str, Any]:
        return {"schema_version": 2, "full_name": doc["name"], "active": True}

    def _v2_to_v3(doc: dict[str, Any]) -> dict[str, Any]:
        parts = doc["full_name"].split(" ", 1)
        return {
            "schema_version": 3,
            "first_name": parts[0],
            "last_name": parts[1] if len(parts) > 1 else "",
            "status": "active" if doc["active"] else "disabled",
        }

    migrations = {1: _v1_to_v2, 2: _v2_to_v3}
    fixtures = {
        "v1_legacy": {"schema_version": 1, "name": "Ada Lovelace"},
        "v2_mid": {"schema_version": 2, "full_name": "Grace Hopper", "active": False},
        "v3_current": {"schema_version": 3, "first_name": "Alan", "last_name": "Turing", "status": "active"},
    }
    required = {"schema_version", "first_name", "last_name", "status"}
    report = verify_fixture_matrix(fixtures, migrations, 3, lambda d: required <= set(d))
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"target_version": 3, "fixtures": len(fixtures)},
        metrics={
            "total_fixtures": report["total"],
            "compatible_fixtures": report["passed"],
            "v1_hops": report["details"]["v1_legacy"]["hops"],
            "v3_hops": report["details"]["v3_current"]["hops"],
        },
        observations=[
            f"All {report['passed']}/{report['total']} historical fixtures upgraded cleanly to v3.",
            "Chained upcasters required 2 hops from v1, 1 from v2, and 0 from v3.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
