"""Invalid-input exception path probe verifying typed defensive validation."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-024",
    "title": "Exception Path Probe",
    "category": "testing_quality",
    "problem_statement": (
        "Feed malformed, boundary-violating, and wrong-type inputs into a target function "
        "to confirm it raises clean expected exception types rather than silently corrupting state."
    ),
    "explanation": (
        "Happy-path tests rarely prove how functions fail. Probing negative values, empty "
        "collections, None, and bad types ensures explicit validation guards raise specific "
        "exceptions (ValueError, TypeError) instead of returning garbage or crashing obscurely."
    ),
    "time_complexity": "O(P * T) for P invalid probes",
    "space_complexity": "O(P) outcome summary records",
    "applications": [
        "Hardening public library entry points against bad caller input",
        "Verifying consistent ValueError vs TypeError API contracts",
        "Checking defensive guards survive refactoring",
    ],
    "limitations": [
        "Static probe lists cannot cover domain-specific malformed combinations.",
        "Only validates exception type, not downstream rollback side effects.",
    ],
    "example_input": "parse_port(value) probed with None, -1, 70000, 'abc', True",
    "example_output": "Matched expected exceptions vs silent accepts or mismatches",
}


def probe_exception_paths(
    fn: Callable[..., Any],
    probes: list[tuple[str, tuple[Any, ...], tuple[type[BaseException], ...]]],
) -> dict[str, Any]:
    """Run invalid-input probes and verify each raises one of its expected exception types."""
    outcomes: list[dict[str, Any]] = []
    matched = 0
    for label, args, expected_types in probes:
        try:
            ret = fn(*args)
            outcomes.append({"probe": label, "ok": False, "actual": f"returned {ret!r}"})
        except expected_types as exc:
            matched += 1
            outcomes.append({"probe": label, "ok": True, "actual": type(exc).__name__})
        except Exception as exc:
            outcomes.append({"probe": label, "ok": False, "actual": f"wrong {type(exc).__name__}"})
    rate = round(matched / len(probes), 4) if probes else 1.0
    return {"total": len(probes), "matched": matched, "guard_rate": rate, "outcomes": outcomes}


def _validate_port(port: int) -> int:
    if isinstance(port, bool) or not isinstance(port, int):
        raise TypeError("port must be an integer")
    if not (1 <= port <= 65535):
        raise ValueError(f"port out of range: {port}")
    return port


def run_experiment() -> dict:
    probes: list[tuple[str, tuple[Any, ...], tuple[type[BaseException], ...]]] = [
        ("none", (None,), (TypeError,)),
        ("bool_true", (True,), (TypeError,)),
        ("string", ("8080",), (TypeError,)),
        ("zero", (0,), (ValueError,)),
        ("negative", (-1,), (ValueError,)),
        ("too_high", (70000,), (ValueError,)),
    ]
    report = probe_exception_paths(_validate_port, probes)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"probes": len(probes)},
        metrics={
            "total_probes": report["total"],
            "matched_guards": report["matched"],
            "guard_rate": report["guard_rate"],
        },
        observations=[
            f"All {report['matched']}/{report['total']} invalid-input probes triggered the expected exception type.",
            "Explicit bool guard prevented True from silently passing as port 1.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
