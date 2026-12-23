"""Repeated seeded output invariance checker using canonical JSON hashing."""

from __future__ import annotations

import hashlib
import json
import random
from collections.abc import Callable
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-019",
    "title": "Determinism Checker",
    "category": "testing_quality",
    "problem_statement": (
        "Verify that a seeded computation yields bit-identical canonical outputs across "
        "repeated invocations and flag non-deterministic hash drifts."
    ),
    "explanation": (
        "Reproducible pipelines require identical results given identical seeds. "
        "Serializing outputs with sorted keys and hashing them with SHA-256 over R runs "
        "exposes hidden global RNG calls, unordered set iteration, or wall-clock leaks."
    ),
    "time_complexity": "O(R * (C + S)) for R runs of cost C and output size S",
    "space_complexity": "O(R) stored digest strings",
    "applications": [
        "Verifying seeded ML data splits and simulations in CI",
        "Ensuring report builders emit reproducible artifacts",
        "Catching accidental global random.* usage instead of local Random()",
    ],
    "limitations": [
        "Cannot detect non-determinism triggered only across different OS/CPU builds.",
        "JSON serialization requires outputs to be JSON-compatible structures.",
    ],
    "example_input": "Local-seeded sampler vs global-random sampler over 5 runs",
    "example_output": "is_deterministic boolean, unique digest count, canonical digest",
}


def digest_output(value: Any) -> str:
    """Return SHA-256 hex digest of canonical JSON representation of value."""
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def check_determinism(fn: Callable[[], Any], *, runs: int = 5) -> dict[str, Any]:
    """Run fn repeatedly and verify all canonical JSON digests match."""
    if runs < 2:
        raise ValueError("runs must be >= 2")
    digests = [digest_output(fn()) for _ in range(runs)]
    unique = set(digests)
    return {
        "runs": runs,
        "deterministic": len(unique) == 1,
        "unique_digests": len(unique),
        "first_digest": digests[0][:16],
    }


def run_experiment() -> dict:
    def seeded_sampler() -> list[int]:
        rng = random.Random(12345)
        return [rng.randint(1, 1000) for _ in range(10)]

    counter = {"n": 0}

    def drifting_sampler() -> list[int]:
        counter["n"] += 1
        return [counter["n"], 42]

    det = check_determinism(seeded_sampler, runs=5)
    nondet = check_determinism(drifting_sampler, runs=5)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"runs": 5},
        metrics={
            "seeded_deterministic": det["deterministic"],
            "seeded_unique_digests": det["unique_digests"],
            "drifting_deterministic": nondet["deterministic"],
            "drifting_unique_digests": nondet["unique_digests"],
        },
        observations=[
            f"Seeded sampler stayed invariant across 5 runs (digest={det['first_digest']}).",
            f"Drifting sampler produced {nondet['unique_digests']} distinct digests across 5 runs.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
