"""Deterministic test fixture builder factory with monotonic sequences and overrides."""

from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-021",
    "title": "Fixture Factory",
    "category": "testing_quality",
    "problem_statement": (
        "Build isolated, repeatable test records with monotonic sequence IDs and "
        "selective field overrides while avoiding shared mutable defaults."
    ),
    "explanation": (
        "Shared module-level dicts cause cross-test state pollution when mutated. "
        "A factory deep-copies static templates, evaluates dynamic sequence callables "
        "per build, and applies keyword overrides for clean test-local intent."
    ),
    "time_complexity": "O(F) per built record of F fields",
    "space_complexity": "O(F) per isolated record copy",
    "applications": [
        "Readable unit-test setup for domain objects and API payloads",
        "Generating unique emails/IDs per batch without random collisions",
        "Eliminating hidden mutation bugs between pytest cases",
    ],
    "limitations": [
        "Deep-copying very large nested fixtures slows high-volume loops.",
        "Does not enforce relational foreign-key consistency across factories.",
    ],
    "example_input": "User factory building 3 records with 1 role override",
    "example_output": "Unique sequential IDs, isolated nested lists, override applied",
}


class FixtureFactory:
    """Deterministic dictionary record factory with sequence counters and overrides."""

    def __init__(self, defaults: dict[str, Any]) -> None:
        self._defaults = defaults
        self._seq = 0

    def reset(self) -> None:
        self._seq = 0

    def build(self, **overrides: Any) -> dict[str, Any]:
        self._seq += 1
        record: dict[str, Any] = {}
        for key, value in self._defaults.items():
            record[key] = value(self._seq) if callable(value) else deepcopy(value)
        for key, value in overrides.items():
            record[key] = deepcopy(value)
        return record

    def build_batch(self, count: int, **overrides: Any) -> list[dict[str, Any]]:
        if count < 0:
            raise ValueError("count must be >= 0")
        return [self.build(**overrides) for _ in range(count)]


def sequence(prefix: str) -> Callable[[int], str]:
    """Create a callable returning prefix + monotonic sequence integer."""
    return lambda n: f"{prefix}{n}"


def run_experiment() -> dict:
    user_factory = FixtureFactory(
        {
            "id": lambda n: n,
            "username": sequence("user_"),
            "role": "member",
            "tags": ["active"],
        }
    )
    batch = user_factory.build_batch(3)
    admin = user_factory.build(role="admin")
    batch[0]["tags"].append("mutated")
    isolated = "mutated" not in batch[1]["tags"] and "mutated" not in admin["tags"]
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"batch_size": 3, "override_role": "admin"},
        metrics={
            "records_built": len(batch) + 1,
            "unique_ids": len({r["id"] for r in [*batch, admin]}),
            "nested_isolation_ok": isolated,
            "admin_role_applied": admin["role"] == "admin",
        },
        observations=[
            "Mutating record 0's tags list left sibling fixtures untouched.",
            "Monotonic sequence generators produced deterministic unique IDs across all 4 records.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
