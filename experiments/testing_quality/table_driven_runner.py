"""Parameterized table-driven test case runner with structured failure summaries."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-022",
    "title": "Table-Driven Runner",
    "category": "testing_quality",
    "problem_statement": (
        "Execute a declarative table of named input/expected cases (including expected "
        "exception types) and produce a unified pass/fail diagnostic report."
    ),
    "explanation": (
        "Table-driven tests separate scenario data from assertion mechanics, eliminating "
        "copy-pasted test functions. Capturing every failure before exiting lets authors "
        "inspect all broken cases in a single run instead of fixing them one by one."
    ),
    "time_complexity": "O(C * T) for C cases with runtime T each",
    "space_complexity": "O(C) for result records",
    "applications": [
        "Parser, formatter, and business-rule matrix verification",
        "Self-contained CLI smoke suites without external plugins",
        "Capturing expected error cases alongside happy paths",
    ],
    "limitations": [
        "Equality checks assume exact match unless a custom comparator is passed.",
        "Runs sequentially without per-case process isolation.",
    ],
    "example_input": "5 percentage-parsing cases (4 valid/error matches, 1 intentional diff)",
    "example_output": "Passed/failed counts and detailed failure entries",
}


@dataclass(frozen=True)
class TableCase:
    """Single declarative table-driven test case."""

    name: str
    args: tuple[Any, ...]
    expected: Any = None
    expected_exc: type[BaseException] | None = None


def run_table_cases(fn: Callable[..., Any], cases: list[TableCase]) -> dict[str, Any]:
    """Execute all table cases and return aggregate counts plus failure diagnostics."""
    failures: list[dict[str, str]] = []
    passed = 0
    for case in cases:
        try:
            actual = fn(*case.args)
        except Exception as exc:
            if case.expected_exc is not None and isinstance(exc, case.expected_exc):
                passed += 1
            else:
                failures.append({"case": case.name, "reason": f"unexpected {type(exc).__name__}: {exc}"})
            continue
        if case.expected_exc is not None:
            failures.append({"case": case.name, "reason": f"expected {case.expected_exc.__name__}, got {actual!r}"})
        elif actual == case.expected:
            passed += 1
        else:
            failures.append({"case": case.name, "reason": f"expected {case.expected!r}, got {actual!r}"})
    return {"total": len(cases), "passed": passed, "failed": len(failures), "failures": failures}


def _safe_divide(a: float, b: float) -> float:
    if b == 0:
        raise ValueError("divisor cannot be zero")
    return a / b


def run_experiment() -> dict:
    cases = [
        TableCase("positive", (10, 2), expected=5.0),
        TableCase("negative", (-9, 3), expected=-3.0),
        TableCase("zero_num", (0, 5), expected=0.0),
        TableCase("div_zero", (4, 0), expected_exc=ValueError),
        TableCase("intentional_mismatch", (7, 2), expected=3.0),
    ]
    report = run_table_cases(_safe_divide, cases)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"case_count": len(cases)},
        metrics={
            "total": report["total"],
            "passed": report["passed"],
            "failed": report["failed"],
            "first_failure_case": report["failures"][0]["case"] if report["failures"] else None,
        },
        observations=[
            f"Executed all {report['total']} cases without aborting early: {report['passed']} passed, {report['failed']} failed.",
            "Expected ValueError case matched cleanly alongside normal return-value assertions.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
