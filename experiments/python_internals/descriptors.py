"""Validated typed data descriptor protocol with bounds and predicate checks."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-009",
    "title": "Validated Typed Data Descriptors",
    "category": "python_internals",
    "problem_statement": (
        "Enforce runtime type, numeric bound, and custom predicate invariants across "
        "multiple model attributes without duplicating @property getter/setter boilerplate."
    ),
    "explanation": (
        "Data descriptors implement __set_name__, __get__, and __set__. Because they live "
        "on the class and define __set__, Python's attribute lookup gives them precedence "
        "over instance __dict__, centralizing validation and storing clean values per instance."
    ),
    "time_complexity": "O(1) per attribute read or validated write",
    "space_complexity": "O(1) per descriptor definition plus instance __dict__ entry",
    "applications": [
        "ORM column and schema validation layers",
        "Typed configuration and telemetry record models",
        "Domain value objects with invariant enforcement",
    ],
    "limitations": [
        "Descriptors require normal class attributes and do not intercept dynamic keys.",
        "Slotted classes need explicit slot names or a WeakKeyDictionary backing store.",
    ],
    "example_input": "ServiceConfig(name='api', port=8080, timeout=2.5)",
    "example_output": "validated config; negative timeout or port 70000 raises ValueError",
}


class ValidatedField[T]:
    """Reusable typed data descriptor with optional numeric bounds and validator."""

    def __init__(
        self,
        expected_type: type[T] | tuple[type[Any], ...],
        *,
        min_value: float | None = None,
        max_value: float | None = None,
        validator: Callable[[T], bool] | None = None,
    ) -> None:
        self.expected_type = expected_type
        self.min_value = min_value
        self.max_value = max_value
        self.validator = validator
        self.attr_name = ""

    def __set_name__(self, owner: type[Any], name: str) -> None:
        self.attr_name = name

    def __get__(self, obj: Any, objtype: type[Any] | None = None) -> T | ValidatedField[T]:
        if obj is None:
            return self
        return obj.__dict__[self.attr_name]

    def __set__(self, obj: Any, value: T) -> None:
        if isinstance(value, bool) and int in (
            self.expected_type if isinstance(self.expected_type, tuple) else (self.expected_type,)
        ):
            raise TypeError(f"{self.attr_name} does not accept bool")
        if not isinstance(value, self.expected_type):
            raise TypeError(f"{self.attr_name} expected {self.expected_type}, got {type(value).__name__}")
        if isinstance(value, (int, float)):
            if self.min_value is not None and value < self.min_value:
                raise ValueError(f"{self.attr_name} must be >= {self.min_value}")
            if self.max_value is not None and value > self.max_value:
                raise ValueError(f"{self.attr_name} must be <= {self.max_value}")
        if self.validator is not None and not self.validator(value):
            raise ValueError(f"{self.attr_name} failed custom predicate")
        obj.__dict__[self.attr_name] = value


class ServiceConfig:
    """Example configuration model guarded by ValidatedField descriptors."""

    name = ValidatedField(str, validator=lambda s: bool(s.strip()))
    port = ValidatedField(int, min_value=1, max_value=65535)
    timeout = ValidatedField((int, float), min_value=0.1, max_value=300.0)

    def __init__(self, name: str, port: int, timeout: float) -> None:
        self.name = name
        self.port = port
        self.timeout = timeout


def run_experiment() -> dict:
    cfg = ServiceConfig("billing-api", 8080, 2.5)
    rejected = 0
    for bad_call in (
        lambda: setattr(cfg, "port", 70000),
        lambda: setattr(cfg, "timeout", -1.0),
        lambda: setattr(cfg, "name", "   "),
        lambda: setattr(cfg, "port", True),
    ):
        try:
            bad_call()
        except (TypeError, ValueError):
            rejected += 1
    return build_result(
        task_id="PI-009",
        title=str(EXPERIMENT_META["title"]),
        parameters={"fields": 3, "invalid_mutations": 4},
        metrics={
            "name": cfg.name,
            "port": cfg.port,
            "timeout": cfg.timeout,
            "rejected_count": rejected,
            "descriptor_on_class": isinstance(ServiceConfig.port, ValidatedField),
        },
        observations=[
            "All invalid type, bool-as-int, range, and predicate mutations were rejected.",
            "Class-level access returns the descriptor instance for metadata inspection.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
