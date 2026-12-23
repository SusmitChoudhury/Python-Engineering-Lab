"""Lightweight executed-line coverage probe built with sys.settrace."""

from __future__ import annotations

import sys
from collections.abc import Callable
from types import FrameType
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-009",
    "title": "Line Coverage Trace",
    "category": "testing_quality",
    "problem_statement": (
        "Record executed line numbers for a target function invocation using Python's "
        "sys.settrace hook and compute line coverage percentage."
    ),
    "explanation": (
        "Coverage tools instrument runtime execution via CPython's trace hook. On each "
        "'line' event matching the target code object, recording frame.f_lineno builds "
        "an exact executed-line set without third-party dependencies."
    ),
    "time_complexity": "O(executed_lines) with interpreter trace overhead",
    "space_complexity": "O(unique_lines)",
    "applications": [
        "Verifying that unit tests reach error-handling branches",
        "Lightweight self-contained diagnostic probes during debugging",
        "Demonstrating how coverage.py collects line hits",
    ],
    "limitations": [
        "sys.settrace slows execution noticeably and is single-threaded per hook.",
        "Line coverage does not distinguish short-circuit boolean sub-expressions.",
    ],
    "example_input": "grade_score(x) exercised with 95 and 72",
    "example_output": "Executed lines set, missed lines, and coverage ratio",
}


def trace_lines(func: Callable[..., Any], *args: Any, **kwargs: Any) -> tuple[Any, set[int]]:
    """Invoke func while recording executed line numbers in its code object."""
    target_code = func.__code__
    hit_lines: set[int] = set()

    def _tracer(frame: FrameType, event: str, arg: Any) -> Any:
        if event == "line" and frame.f_code is target_code:
            hit_lines.add(frame.f_lineno)
        return _tracer

    previous = sys.gettrace()
    sys.settrace(_tracer)
    try:
        result = func(*args, **kwargs)
    finally:
        sys.settrace(previous)
    return result, hit_lines


def executable_body_lines(func: Callable[..., Any]) -> set[int]:
    """Extract executable bytecode line numbers from func.__code__.co_lines()."""
    return {line for _, _, line in func.__code__.co_lines() if line is not None and line > func.__code__.co_firstlineno}


def coverage_report(func: Callable[..., Any], calls: list[tuple[Any, ...]]) -> dict[str, Any]:
    """Run multiple call argument tuples and summarize combined line coverage."""
    covered: set[int] = set()
    for args in calls:
        _, hits = trace_lines(func, *args)
        covered |= hits
    all_lines = executable_body_lines(func)
    missed = sorted(all_lines - covered)
    ratio = round(len(covered & all_lines) / len(all_lines), 4) if all_lines else 1.0
    return {
        "total_lines": len(all_lines),
        "covered_count": len(covered & all_lines),
        "missed_lines": missed,
        "coverage": ratio,
    }


def _sample_grade(score: int) -> str:
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 70:
        return "C"
    return "F"


def run_experiment() -> dict:
    partial = coverage_report(_sample_grade, [(95,), (72,)])
    full = coverage_report(_sample_grade, [(95,), (85,), (72,), (40,)])
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"target": "_sample_grade", "partial_calls": 2, "full_calls": 4},
        metrics={
            "total_executable_lines": full["total_lines"],
            "partial_coverage": partial["coverage"],
            "partial_missed_count": len(partial["missed_lines"]),
            "full_coverage": full["coverage"],
        },
        observations=[
            f"Two inputs covered {partial['coverage'] * 100:.1f}% of lines, missing {len(partial['missed_lines'])}.",
            f"Adding B and F branch inputs raised coverage to {full['coverage'] * 100:.1f}%.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
