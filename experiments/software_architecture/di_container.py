"""Lightweight dependency injection container with singleton and transient scopes."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-014",
    "title": "Dependency Injection Container",
    "category": "software_architecture",
    "problem_statement": (
        "Decouple object wiring from business classes using a minimal DI container "
        "supporting singleton and transient lifetimes plus circular-dependency detection."
    ),
    "explanation": (
        "Container stores factory callables keyed by token name along with a lifetime "
        "flag. A resolution stack tracks in-flight tokens to raise ValueError on cycles; "
        "singletons cache their first created instance while transients build anew."
    ),
    "time_complexity": "O(d) resolution across dependency graph depth d",
    "space_complexity": "O(k) for k registered providers and cached singletons",
    "applications": [
        "FastAPI/service composition wiring repositories, clocks, and clients",
        "Test harnesses overriding single providers with deterministic fakes",
        "Plugin architectures sharing expensive connection pools safely",
    ],
    "limitations": [
        "String-token resolution sacrifices static type checking unless wrapped carefully.",
        "Explicit constructor passing is clearer for small applications without deep graphs.",
    ],
    "example_input": "register singleton 'clock', transient 'service' depending on 'clock'",
    "example_output": "two resolves share identical clock instance but distinct service instances",
}


class Container:
    """Minimal DI container with singleton/transient scopes and cycle detection."""

    def __init__(self) -> None:
        self._factories: dict[str, tuple[Callable[[Container], Any], bool]] = {}
        self._singletons: dict[str, Any] = {}
        self._resolving: list[str] = []

    def register(
        self, token: str, factory: Callable[[Container], Any], *, singleton: bool = False
    ) -> None:
        self._factories[token] = (factory, singleton)
        self._singletons.pop(token, None)

    def resolve(self, token: str) -> Any:
        if token in self._resolving:
            cycle = " -> ".join([*self._resolving, token])
            raise ValueError(f"circular dependency detected: {cycle}")
        if token not in self._factories:
            raise KeyError(f"unregistered dependency token: {token}")
        factory, is_singleton = self._factories[token]
        if is_singleton and token in self._singletons:
            return self._singletons[token]
        self._resolving.append(token)
        try:
            instance = factory(self)
        finally:
            self._resolving.pop()
        if is_singleton:
            self._singletons[token] = instance
        return instance


def run_experiment() -> dict:
    c = Container()
    c.register("config", lambda _c: {"env": "prod"}, singleton=True)
    c.register("service", lambda ctr: {"cfg": ctr.resolve("config"), "id": object()}, singleton=False)
    s1 = c.resolve("service")
    s2 = c.resolve("service")

    c.register("a", lambda ctr: ctr.resolve("b"))
    c.register("b", lambda ctr: ctr.resolve("a"))
    cycle_caught = False
    try:
        c.resolve("a")
    except ValueError:
        cycle_caught = True

    return build_result(
        task_id="SA-014",
        title=EXPERIMENT_META["title"],
        parameters={"tokens": ["config (singleton)", "service (transient)"]},
        metrics={
            "singleton_shared": s1["cfg"] is s2["cfg"],
            "transient_distinct": s1 is not s2,
            "cycle_detected": cycle_caught,
        },
        observations=[
            "Singleton config resolved to the exact same object across multiple service builds.",
            "Resolution stack caught the A -> B -> A dependency cycle deterministically.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
