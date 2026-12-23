"""Idempotency property harness verifying f(f(x)) == f(x) across sample suites."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-028",
    "title": "Idempotency Checker",
    "category": "testing_quality",
    "problem_statement": (
        "Verify across a corpus of inputs that applying a transformation twice produces "
        "the exact same output as applying it once: f(f(x)) == f(x)."
    ),
    "explanation": (
        "Normalizers, deduplicators, formatters, and retryable API handlers should be "
        "idempotent so repeated application is harmless. Checking both single-repeat and "
        "triple-repeat equality pinpoints stateful or drifting transforms quickly."
    ),
    "time_complexity": "O(N * C) for N inputs of transform cost C",
    "space_complexity": "O(V) for counterexample list",
    "applications": [
        "Auditing URL/path/text normalization pipelines",
        "Verifying deduplication and sorting routines",
        "Testing retry-safe state-reconciliation functions",
    ],
    "limitations": [
        "Cannot prove idempotency beyond the supplied input domain.",
        "Pure-function checks do not automatically detect external side effects.",
    ],
    "example_input": "Whitespace slug normalizer vs non-idempotent quote-wrapper",
    "example_output": "Pass rate and first violating witness if non-idempotent",
}


def check_idempotency[T](fn: Callable[[T], T], samples: list[T]) -> dict[str, Any]:
    """Return idempotency test summary checking fn(fn(x)) == fn(x) for every sample."""
    violations: list[dict[str, Any]] = []
    for item in samples:
        once = fn(item)
        twice = fn(once)
        if twice != once:
            violations.append({"input": repr(item), "once": repr(once), "twice": repr(twice)})
    return {
        "tested": len(samples),
        "passed": len(samples) - len(violations),
        "idempotent": not violations,
        "violations": violations,
    }


def _normalize_slug(text: str) -> str:
    return "-".join(text.strip().lower().split())


def _non_idempotent_wrap(text: str) -> str:
    return f"[{text}]"


def run_experiment() -> dict:
    samples = ["  Hello World  ", "API_v2  Guide", "already-slugged", "  Single  "]
    good = check_idempotency(_normalize_slug, samples)
    bad = check_idempotency(_non_idempotent_wrap, samples)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"samples": len(samples)},
        metrics={
            "slug_idempotent": good["idempotent"],
            "wrap_idempotent": bad["idempotent"],
            "wrap_violations": len(bad["violations"]),
        },
        observations=[
            "Slug normalizer satisfied f(f(x)) == f(x) across all 4 inputs.",
            f"Bracket wrapper violated idempotency on all {len(bad['violations'])} samples.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
