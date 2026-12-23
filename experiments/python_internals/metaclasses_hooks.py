"""Plugin registration via __init_subclass__ hooks and a strict metaclass."""

from __future__ import annotations

from typing import Any, ClassVar

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-010",
    "title": "Metaclass and __init_subclass__ Plugin Hooks",
    "category": "python_internals",
    "problem_statement": (
        "Auto-register concrete plugin subclasses and enforce required class attributes "
        "at class-definition time instead of discovering mistakes at runtime."
    ),
    "explanation": (
        "__init_subclass__ provides a lightweight hook for registering subclasses with "
        "keyword parameters. A custom metaclass extends class creation further by "
        "validating namespace contracts and sealing duplicate plugin names before use."
    ),
    "time_complexity": "O(1) registration at class creation and registry lookup",
    "space_complexity": "O(P) for P registered plugin classes",
    "applications": [
        "Codec, parser, and exporter plugin registries",
        "Framework command and handler discovery",
        "Compile-time enforcement of class contract attributes",
    ],
    "limitations": [
        "Multiple inheritance with distinct metaclasses triggers layout conflicts.",
        "Registration occurs on import, so unused modules will not appear automatically.",
    ],
    "example_input": "class JsonCodec(BaseCodec, codec_name='json')",
    "example_output": "registry contains 'json' -> JsonCodec; duplicate or missing contract raises",
}


class ContractMeta(type):
    """Metaclass requiring concrete subclasses to define a callable encode method."""

    def __new__(
        mcs,
        name: str,
        bases: tuple[type[Any], ...],
        namespace: dict[str, Any],
        **kwargs: Any,
    ) -> ContractMeta:
        cls = super().__new__(mcs, name, bases, namespace, **kwargs)
        if not namespace.get("_abstract", False) and not callable(getattr(cls, "encode", None)):
            raise TypeError(f"{name} must define a callable encode(data) method")
        return cls


class BaseCodec(metaclass=ContractMeta):
    """Base codec auto-registering subclasses through __init_subclass__."""

    _abstract: ClassVar[bool] = True
    registry: ClassVar[dict[str, type[BaseCodec]]] = {}

    def __init_subclass__(cls, *, codec_name: str | None = None, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        if codec_name is None:
            return
        if codec_name in BaseCodec.registry:
            raise ValueError(f"Duplicate codec name: {codec_name}")
        cls.codec_name = codec_name
        BaseCodec.registry[codec_name] = cls

    codec_name: ClassVar[str] = ""

    def encode(self, text: str) -> str:
        raise NotImplementedError


def build_demo_registry() -> dict[str, type[BaseCodec]]:
    """Create isolated demo subclasses to avoid polluting module state."""
    local_registry: dict[str, type[BaseCodec]] = {}

    class LocalBase(metaclass=ContractMeta):
        _abstract: ClassVar[bool] = True

        def __init_subclass__(cls, *, codec_name: str | None = None, **kwargs: Any) -> None:
            super().__init_subclass__(**kwargs)
            if codec_name is None:
                return
            if codec_name in local_registry:
                raise ValueError(f"Duplicate codec name: {codec_name}")
            local_registry[codec_name] = cls

        def encode(self, text: str) -> str:
            raise NotImplementedError

    class UpperCodec(LocalBase, codec_name="upper"):
        def encode(self, text: str) -> str:
            return text.upper()

    class ReverseCodec(LocalBase, codec_name="reverse"):
        def encode(self, text: str) -> str:
            return text[::-1]

    _ = (UpperCodec, ReverseCodec)
    return local_registry


def run_experiment() -> dict:
    registry = build_demo_registry()
    outputs = {name: cls().encode("lab") for name, cls in sorted(registry.items())}
    contract_rejected = False
    try:

        class BrokenCodec(metaclass=ContractMeta):
            pass

        _ = BrokenCodec
    except TypeError:
        contract_rejected = True
    return build_result(
        task_id="PI-010",
        title=str(EXPERIMENT_META["title"]),
        parameters={"sample_input": "lab", "registered_codecs": sorted(registry)},
        metrics={
            "registry_count": len(registry),
            "outputs": outputs,
            "contract_rejected": contract_rejected,
        },
        observations=[
            "__init_subclass__ registered codec subclasses cleanly via keyword arguments.",
            "ContractMeta blocked defining a concrete class missing a callable encode method.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
