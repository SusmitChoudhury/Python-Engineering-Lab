"""Functional composition using singledispatch, partial, and reduce pipelines."""

from __future__ import annotations

from collections.abc import Callable
from functools import partial, reduce, singledispatch
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-015",
    "title": "Functools Dispatch and Reduce Pipelines",
    "category": "python_internals",
    "problem_statement": (
        "Replace sprawling isinstance() chains with extensible single-dispatch handlers "
        "and build declarative data-transformation pipelines using partial and reduce."
    ),
    "explanation": (
        "functools.singledispatch selects implementations by the runtime type of the first "
        "argument following MRO order. partial freezes configuration arguments, and reduce "
        "composes unary stages left-to-right into a reusable pipeline."
    ),
    "time_complexity": "O(1) cached type dispatch; O(S * N) for S stages over N items",
    "space_complexity": "O(N) intermediate outputs per pipeline stage",
    "applications": [
        "Extensible serializers and pretty-printers",
        "Event normalization and scoring pipelines",
        "Configurable middleware chains without wrapper classes",
    ],
    "limitations": [
        "singledispatch only inspects the first positional argument.",
        "Deeply nested reduce pipelines can be harder to debug than explicit loops.",
    ],
    "example_input": "summarize({'a': 1, 'b': 2}), summarize([1, 2, 3]), compose(scale, clamp)",
    "example_output": "type-dispatched summaries and transformed numeric sequence",
}


@singledispatch
def summarize(value: Any) -> str:
    """Return a concise structural summary dispatched by runtime type."""
    return f"other:{type(value).__name__}"


@summarize.register
def _(value: int) -> str:
    return f"int:{value}"


@summarize.register
def _(value: str) -> str:
    return f"str(len={len(value)})"


@summarize.register
def _(value: list) -> str:
    return f"list(len={len(value)})"


@summarize.register
def _(value: dict) -> str:
    return f"dict(keys={len(value)})"


def apply_pipeline[T](initial: T, *stages: Callable[[T], T]) -> T:
    """Fold unary transformation stages sequentially with functools.reduce."""
    return reduce(lambda acc, fn: fn(acc), stages, initial)


def scale_all(items: list[float], *, factor: float) -> list[float]:
    return [round(x * factor, 4) for x in items]


def clamp_all(items: list[float], *, low: float, high: float) -> list[float]:
    return [max(low, min(high, x)) for x in items]


def add_offset(items: list[float], *, offset: float) -> list[float]:
    return [round(x + offset, 4) for x in items]


def run_experiment() -> dict:
    samples: list[Any] = [42, "python", [1, 2, 3], {"a": 1, "b": 2}, (1, 2)]
    summaries = [summarize(item) for item in samples]
    transformed = apply_pipeline(
        [1.0, 4.0, 10.0, -2.0],
        partial(scale_all, factor=1.5),
        partial(clamp_all, low=0.0, high=10.0),
        partial(add_offset, offset=0.5),
    )
    return build_result(
        task_id="PI-015",
        title=str(EXPERIMENT_META["title"]),
        parameters={"samples": len(samples), "pipeline_stages": 3},
        metrics={
            "summaries": summaries,
            "transformed": transformed,
            "registered_types": len(summarize.registry),
        },
        observations=[
            "singledispatch routed int, str, list, dict, and fallback tuple without isinstance branches.",
            "partial + reduce composed scale, clamp, and offset stages into a pure transformation.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
