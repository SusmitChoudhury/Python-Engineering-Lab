"""Operator overloading with immutable numeric Vector2D dunder data model."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-012",
    "title": "Dunder Numeric Vector Data Model",
    "category": "python_internals",
    "problem_statement": (
        "Model a 2D Euclidean vector that integrates naturally with Python arithmetic, "
        "scalar multiplication, unary negation, abs(), equality, hashing, and unpacking."
    ),
    "explanation": (
        "Implementing __add__, __sub__, __mul__, __rmul__, __neg__, __abs__, and __iter__ "
        "while returning NotImplemented for unknown types lets Python dispatch reflected "
        "operators cleanly and raise standard TypeError messages when incompatible."
    ),
    "time_complexity": "O(1) for all arithmetic, comparison, and norm operations",
    "space_complexity": "O(1) per immutable slotted vector instance",
    "applications": [
        "Physics, geometry, and graphics math primitives",
        "Financial quantity and unit-safe numeric wrappers",
        "Readable scientific DSLs built on standard Python operators",
    ],
    "limitations": [
        "Floating-point equality can surprise callers; use math.isclose for tolerances.",
        "Returning NotImplemented relies on the peer type not defining unsafe coercions.",
    ],
    "example_input": "v1 = Vector2D(3, 4); v2 = Vector2D(1, -2)",
    "example_output": "v1 + v2 == Vector2D(4, 2), abs(v1) == 5.0, 2 * v1 == Vector2D(6, 8)",
}


@dataclass(frozen=True, slots=True)
class Vector2D:
    """Immutable 2D vector supporting core Python numeric protocols."""

    x: float
    y: float

    def __add__(self, other: object) -> Vector2D:
        if not isinstance(other, Vector2D):
            return NotImplemented
        return Vector2D(self.x + other.x, self.y + other.y)

    def __sub__(self, other: object) -> Vector2D:
        if not isinstance(other, Vector2D):
            return NotImplemented
        return Vector2D(self.x - other.x, self.y - other.y)

    def __mul__(self, scalar: object) -> Vector2D:
        if isinstance(scalar, bool) or not isinstance(scalar, (int, float)):
            return NotImplemented
        return Vector2D(self.x * scalar, self.y * scalar)

    def __rmul__(self, scalar: object) -> Vector2D:
        return self.__mul__(scalar)

    def __neg__(self) -> Vector2D:
        return Vector2D(-self.x, -self.y)

    def __abs__(self) -> float:
        return math.hypot(self.x, self.y)

    def __iter__(self) -> Any:
        yield self.x
        yield self.y

    def dot(self, other: Vector2D) -> float:
        return self.x * other.x + self.y * other.y


def run_experiment() -> dict:
    v1 = Vector2D(3.0, 4.0)
    v2 = Vector2D(1.0, -2.0)
    added = v1 + v2
    scaled = 2.5 * v1
    negated = -v2
    unique = {v1, Vector2D(3.0, 4.0), v2}
    return build_result(
        task_id="PI-012",
        title=str(EXPERIMENT_META["title"]),
        parameters={"v1": list(v1), "v2": list(v2), "scalar": 2.5},
        metrics={
            "sum": list(added),
            "diff": list(v1 - v2),
            "rmul_scaled": list(scaled),
            "negated_v2": list(negated),
            "norm_v1": abs(v1),
            "dot_product": v1.dot(v2),
            "unique_set_size": len(unique),
        },
        observations=[
            "Reflected __rmul__ enabled left-hand scalar multiplication (2.5 * v1).",
            "Frozen slotted dataclass semantics kept Vector2D hashable for set deduplication.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
