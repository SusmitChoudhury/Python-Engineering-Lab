"""Partial exception handling with ExceptionGroup and except* syntax."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-029",
    "title": "ExceptionGroup and except* Handling",
    "category": "python_internals",
    "problem_statement": (
        "Aggregate multiple concurrent or batch validation errors and selectively "
        "handle recoverable categories while allowing unrecoverable errors to propagate."
    ),
    "explanation": (
        "PEP 654 introduced ExceptionGroup and except*. Each except* handler matches "
        "a subset of leaf exceptions, wraps matches in a subgroup, and automatically "
        "re-raises any unmatched residual exceptions as a smaller ExceptionGroup."
    ),
    "time_complexity": "O(E) proportional to the number of exceptions E in the group",
    "space_complexity": "O(E) for partitioned subgroup objects",
    "applications": [
        "Handling parallel failures raised by asyncio.TaskGroup",
        "Collecting multi-field schema validation errors in one pass",
        "Batch job error routing (retry transient, fail fatal)",
    ],
    "limitations": [
        "except* cannot be mixed with regular except clauses in the same try block.",
        "Control-flow statements like return/break/continue are disallowed inside except*.",
    ],
    "example_input": "ExceptionGroup('batch', [ValueError, TimeoutError, KeyError])",
    "example_output": "handled ValueError + TimeoutError; KeyError propagated as residual group",
}


def partition_errors(group: ExceptionGroup[Exception]) -> dict[str, list[str]]:
    """Handle ValueError and TimeoutError selectively; record unhandled residuals."""
    handled_value: list[str] = []
    handled_timeout: list[str] = []
    unhandled: list[str] = []

    try:
        try:
            raise group
        except* ValueError as eg:
            handled_value.extend(str(exc) for exc in eg.exceptions)
        except* TimeoutError as eg:
            handled_timeout.extend(str(exc) for exc in eg.exceptions)
    except ExceptionGroup as residual:
        unhandled.extend(f"{type(exc).__name__}: {exc}" for exc in residual.exceptions)

    return {
        "value_errors": handled_value,
        "timeout_errors": handled_timeout,
        "unhandled_residuals": unhandled,
    }


def collect_batch_failures() -> ExceptionGroup[Exception]:
    """Build a representative ExceptionGroup from simulated batch tasks."""
    return ExceptionGroup(
        "batch_failures",
        [
            ValueError("bad port number"),
            TimeoutError("upstream timed out"),
            ValueError("negative retry count"),
            KeyError("missing tenant_id"),
        ],
    )


def run_experiment() -> dict:
    group = collect_batch_failures()
    result = partition_errors(group)
    return build_result(
        task_id="PI-029",
        title=str(EXPERIMENT_META["title"]),
        parameters={"total_leaf_exceptions": len(group.exceptions)},
        metrics={
            **result,
            "handled_count": len(result["value_errors"]) + len(result["timeout_errors"]),
            "residual_count": len(result["unhandled_residuals"]),
        },
        observations=[
            "except* cleanly split ValueError and TimeoutError into separate handler blocks.",
            "Unmatched KeyError remained wrapped in the residual ExceptionGroup and propagated.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
