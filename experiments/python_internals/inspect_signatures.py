"""Runtime callable binding and type validation using inspect.signature."""

from __future__ import annotations

import inspect
from collections.abc import Callable
from typing import Any, get_type_hints

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-020",
    "title": "inspect.signature Binding Validator",
    "category": "python_internals",
    "problem_statement": (
        "Validate arbitrary positional and keyword arguments against a callable's "
        "signature and declared type hints before invoking the underlying handler."
    ),
    "explanation": (
        "inspect.signature(fn).bind() enforces exact parameter names, arity, and "
        "positional/keyword-only constraints. apply_defaults() fills omitted parameters, "
        "and typing.get_type_hints resolves postponed annotations for basic runtime checks."
    ),
    "time_complexity": "O(P) for a callable with P parameters",
    "space_complexity": "O(P) for bound argument mapping",
    "applications": [
        "Plugin RPC dispatchers validating user JSON payloads",
        "CLI argument routers derived directly from Python functions",
        "Pre-flight contract validation in workflow engines",
    ],
    "limitations": [
        "Generic subscripted hints (e.g. list[int]) require deeper recursive checking.",
        "Signature inspection per call is slower than direct Python invocation.",
    ],
    "example_input": "bind_and_validate(schedule_job, 'backup', retries=2)",
    "example_output": "bound={'name': 'backup', 'retries': 2, 'dry_run': False}",
}


def bind_and_validate(func: Callable[..., Any], *args: Any, **kwargs: Any) -> dict[str, Any]:
    """Bind arguments to func, apply defaults, and verify simple annotated types."""
    sig = inspect.signature(func)
    bound = sig.bind(*args, **kwargs)
    bound.apply_defaults()
    hints = get_type_hints(func)
    for param_name, value in bound.arguments.items():
        expected = hints.get(param_name)
        if expected is None or expected is Any:
            continue
        if isinstance(expected, type) and not isinstance(value, expected):
            raise TypeError(
                f"Argument '{param_name}' expected {expected.__name__}, got {type(value).__name__}"
            )
    return dict(bound.arguments)


def schedule_job(name: str, /, retries: int = 3, *, dry_run: bool = False) -> str:
    return f"{name}:retries={retries}:dry_run={dry_run}"


def run_experiment() -> dict:
    valid_args = bind_and_validate(schedule_job, "nightly-backup", retries=2)
    sig = inspect.signature(schedule_job)
    kinds = {name: param.kind.name for name, param in sig.parameters.items()}
    errors: dict[str, str] = {}
    for label, fn in (
        ("wrong_type", lambda: bind_and_validate(schedule_job, "job", retries="two")),
        ("positional_kwonly", lambda: bind_and_validate(schedule_job, "job", 1, True)),
    ):
        try:
            fn()
        except TypeError as exc:
            errors[label] = str(exc)
    return build_result(
        task_id="PI-020",
        title=str(EXPERIMENT_META["title"]),
        parameters={"target": "schedule_job"},
        metrics={
            "parameter_kinds": kinds,
            "bound_arguments": valid_args,
            "validation_errors_caught": len(errors),
            "error_labels": sorted(errors),
        },
        observations=[
            "Signature binding populated the default dry_run=False alongside explicit values.",
            "Both a mismatched annotation type and a kw-only positional violation were caught.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
