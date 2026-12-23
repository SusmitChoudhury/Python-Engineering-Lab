"""Custom DeprecationWarning emission, capture, and strict escalation."""

from __future__ import annotations

import warnings

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-030",
    "title": "Warnings Capture and Deprecation Filtering",
    "category": "python_internals",
    "problem_statement": (
        "Signal deprecated APIs with a custom warning subclass, capture emitted notices "
        "deterministically in tests, and promote warnings to exceptions in strict mode."
    ),
    "explanation": (
        "warnings.warn(..., stacklevel=2) blames the caller rather than the helper. "
        "warnings.catch_warnings(record=True) isolates filter state per block so tests "
        "can assert warning categories, messages, or strict error promotion safely."
    ),
    "time_complexity": "O(F) over active filter rules F per emitted warning",
    "space_complexity": "O(W) for W captured WarningMessage records",
    "applications": [
        "Safe library API deprecation migrations",
        "CI strict-mode builds converting warnings into failures",
        "Non-fatal data quality notices in batch jobs",
    ],
    "limitations": [
        "Global warning filters are not thread-safe around catch_warnings mutations.",
        "Default Python filters suppress DeprecationWarning outside __main__.",
    ],
    "example_input": "legacy_multiply(6, 7) under 'always' vs 'error' filter",
    "example_output": "captured 1 LabDeprecationWarning; error mode raised LabDeprecationWarning",
}


class LabDeprecationWarning(DeprecationWarning):
    """Domain-specific deprecation warning for legacy API calls."""


def legacy_multiply(a: int, b: int) -> int:
    """Deprecated helper emitting LabDeprecationWarning pointing to caller."""
    warnings.warn(
        "legacy_multiply() is deprecated; use a * b directly",
        category=LabDeprecationWarning,
        stacklevel=2,
    )
    return a * b


def capture_deprecation(a: int, b: int) -> tuple[int, list[dict[str, str]]]:
    """Call legacy_multiply while capturing all LabDeprecationWarning records."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", LabDeprecationWarning)
        value = legacy_multiply(a, b)
    records = [
        {"category": item.category.__name__, "message": str(item.message)}
        for item in caught
    ]
    return value, records


def run_experiment() -> dict:
    value, captured = capture_deprecation(6, 7)
    raised_in_strict = False
    with warnings.catch_warnings():
        warnings.simplefilter("error", LabDeprecationWarning)
        try:
            legacy_multiply(6, 7)
        except LabDeprecationWarning:
            raised_in_strict = True
    return build_result(
        task_id="PI-030",
        title=str(EXPERIMENT_META["title"]),
        parameters={"inputs": [6, 7]},
        metrics={
            "result": value,
            "captured_count": len(captured),
            "captured_warnings": captured,
            "raised_in_strict_mode": raised_in_strict,
        },
        observations=[
            "catch_warnings(record=True) isolated filter rules and captured the custom subclass.",
            "Switching the filter action to 'error' escalated the warning to a catchable exception.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
