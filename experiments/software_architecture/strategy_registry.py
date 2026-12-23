"""Pluggable Strategy dispatch registry replacing conditional branching."""

from __future__ import annotations

from collections.abc import Callable

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-001",
    "title": "Strategy Dispatch Registry",
    "category": "software_architecture",
    "problem_statement": (
        "Replace sprawling if/elif pricing logic with an extensible registry mapping "
        "strategy names to interchangeable callables conforming to a shared signature."
    ),
    "explanation": (
        "StrategyRegistry stores named pricing functions in a dictionary and supports "
        "decorator-based registration plus strict duplicate detection. Adding a new "
        "discount tier requires zero edits to existing dispatch code (Open/Closed Principle)."
    ),
    "time_complexity": "O(1) strategy lookup and registration",
    "space_complexity": "O(k) for k registered strategies",
    "applications": [
        "Dynamic pricing, tax, shipping, and fee calculators",
        "Swappable compression, serialization, or scoring backends",
        "Multi-tenant rule dispatch keyed by tenant configuration",
    ],
    "limitations": [
        "Does not prevent incompatible side effects inside registered callables.",
        "Dynamic name lookup trades static exhaustiveness checks for runtime errors.",
    ],
    "example_input": "amount=200.0 with 'standard', 'vip', and 'bulk' strategies",
    "example_output": "standard=200.0, vip=170.0, bulk=160.0",
}


class StrategyRegistry[T, R]:
    """Generic named dispatch registry for single-argument strategies."""

    def __init__(self) -> None:
        self._strategies: dict[str, Callable[[T], R]] = {}

    def register(self, name: str, fn: Callable[[T], R]) -> None:
        if name in self._strategies:
            raise ValueError(f"strategy already registered: {name}")
        self._strategies[name] = fn

    def strategy(self, name: str) -> Callable[[Callable[[T], R]], Callable[[T], R]]:
        def decorator(fn: Callable[[T], R]) -> Callable[[T], R]:
            self.register(name, fn)
            return fn

        return decorator

    def dispatch(self, name: str, payload: T) -> R:
        if name not in self._strategies:
            raise KeyError(f"unknown strategy: {name}")
        return self._strategies[name](payload)

    def names(self) -> list[str]:
        return sorted(self._strategies)


def build_pricing_registry() -> StrategyRegistry[float, float]:
    reg: StrategyRegistry[float, float] = StrategyRegistry()
    reg.register("standard", lambda amt: round(amt, 2))
    reg.register("vip", lambda amt: round(amt * 0.85, 2))
    reg.register("bulk", lambda amt: round(amt * 0.80 if amt >= 100.0 else amt, 2))
    return reg


def run_experiment() -> dict:
    reg = build_pricing_registry()
    amount = 200.0
    quotes = {name: reg.dispatch(name, amount) for name in reg.names()}

    return build_result(
        task_id="SA-001",
        title=EXPERIMENT_META["title"],
        parameters={"amount": amount, "strategies": reg.names()},
        metrics={
            "quotes": quotes,
            "registered_count": len(reg.names()),
            "max_discount": round(amount - min(quotes.values()), 2),
        },
        observations=[
            "Dispatch resolved every pricing tier in O(1) dictionary lookup with zero branching.",
            "Duplicate registration guards prevent accidental silent overrides.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
