"""Composable Specification pattern with AND, OR, and NOT boolean combinators."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-011",
    "title": "Composable Specification Pattern",
    "category": "software_architecture",
    "problem_statement": (
        "Encapsulate reusable business predicates as objects that combine cleanly "
        "via logical &, |, and ~ operators without duplicating filter logic."
    ),
    "explanation": (
        "Spec[T] wraps a predicate callable and overloads __and__, __or__, and __invert__ "
        "to construct composite specifications while preserving readable rule descriptions."
    ),
    "time_complexity": "O(p) per item for p atomic specifications",
    "space_complexity": "O(p) specification tree nodes",
    "applications": [
        "Eligibility rules in lending, insurance, and promotions engines",
        "Reusable search filters shared across API validation and UI",
        "Policy-as-code checks composed from small atomic predicates",
    ],
    "limitations": [
        "Pure Python callables cannot automatically compile down to SQL WHERE clauses.",
        "Deeply nested combinators can hurt debuggability without structured rule labels.",
    ],
    "example_input": "(in_stock & max_price(50)) & ~clearance on 4 sample products",
    "example_output": "matched=['Keyboard']",
}


@dataclass(frozen=True, slots=True)
class Spec[T]:
    predicate: Callable[[T], bool]
    label: str = "spec"

    def is_satisfied_by(self, candidate: T) -> bool:
        return self.predicate(candidate)

    def __and__(self, other: Spec[T]) -> Spec[T]:
        return Spec(
            lambda c: self.predicate(c) and other.predicate(c),
            f"({self.label} AND {other.label})",
        )

    def __or__(self, other: Spec[T]) -> Spec[T]:
        return Spec(
            lambda c: self.predicate(c) or other.predicate(c),
            f"({self.label} OR {other.label})",
        )

    def __invert__(self) -> Spec[T]:
        return Spec(lambda c: not self.predicate(c), f"(NOT {self.label})")


@dataclass(frozen=True, slots=True)
class Product:
    name: str
    price: float
    stock: int
    clearance: bool


def run_experiment() -> dict:
    catalog = [
        Product("Keyboard", 45.0, 12, False),
        Product("Monitor", 299.0, 4, False),
        Product("Cable", 9.0, 0, False),
        Product("Mouse", 25.0, 6, True),
    ]
    in_stock = Spec[Product](lambda p: p.stock > 0, "in_stock")
    affordable = Spec[Product](lambda p: p.price <= 50.0, "price<=50")
    clearance = Spec[Product](lambda p: p.clearance, "clearance")
    eligible = in_stock & affordable & ~clearance
    fallback = eligible | Spec[Product](lambda p: p.price < 30.0 and p.stock > 0, "cheap_avail")

    return build_result(
        task_id="SA-011",
        title=EXPERIMENT_META["title"],
        parameters={"catalog_size": len(catalog)},
        metrics={
            "eligible_expression": eligible.label,
            "eligible_items": [p.name for p in catalog if eligible.is_satisfied_by(p)],
            "fallback_items": [p.name for p in catalog if fallback.is_satisfied_by(p)],
        },
        observations=[
            "Atomic predicates composed cleanly with Python bitwise boolean operators.",
            "Rule expression labels documented the exact filter tree for audit clarity.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
