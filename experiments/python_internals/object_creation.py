"""Instance interning and flyweight object pool using __new__."""

from __future__ import annotations

from typing import Any, ClassVar

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-018",
    "title": "Object Creation and Flyweight Pool",
    "category": "python_internals",
    "problem_statement": (
        "Deduplicate high-frequency immutable token objects so equal keys share a single "
        "allocated instance, cutting heap allocations and enabling identity comparisons."
    ),
    "explanation": (
        "Python calls __new__ before __init__ to allocate an object. By consulting a "
        "canonical pool dict inside __new__ and guarding initialization, repeated "
        "constructions return the existing flyweight instance with identical object id."
    ),
    "time_complexity": "O(1) amortized lookup and interning per construction",
    "space_complexity": "O(U) for U unique interned keys instead of O(N) total references",
    "applications": [
        "Compiler AST identifier and symbol tables",
        "Log tag, currency code, and status enum flyweights",
        "Deduplicated label caches in ETL pipelines",
    ],
    "limitations": [
        "A strong-reference pool retains every unique key for the process lifetime.",
        "Mutable attributes on shared flyweights leak across unrelated callers.",
    ],
    "example_input": "tokens = [InternedTag(k) for k in ['api', 'db', 'api', 'db', 'cache']]",
    "example_output": "5 references backed by 3 unique instances; reuse_hits=2",
}


class InternedTag:
    """Immutable slotted flyweight tag interned via __new__."""

    __slots__ = ("label",)
    _pool: ClassVar[dict[str, InternedTag]] = {}
    _stats: ClassVar[dict[str, int]] = {"created": 0, "reused": 0}

    label: str

    def __new__(cls, label: str) -> InternedTag:
        normalized = label.strip().lower()
        if not normalized:
            raise ValueError("label cannot be empty")
        existing = cls._pool.get(normalized)
        if existing is not None:
            cls._stats["reused"] += 1
            return existing
        instance = super().__new__(cls)
        object.__setattr__(instance, "label", normalized)
        cls._pool[normalized] = instance
        cls._stats["created"] += 1
        return instance

    def __setattr__(self, name: str, value: Any) -> None:
        raise AttributeError(f"{type(self).__name__} is immutable")

    @classmethod
    def reset_pool(cls) -> None:
        cls._pool.clear()
        cls._stats["created"] = 0
        cls._stats["reused"] = 0

    @classmethod
    def pool_stats(cls) -> dict[str, int]:
        return {"pool_size": len(cls._pool), **cls._stats}


def run_experiment() -> dict:
    InternedTag.reset_pool()
    raw = ["API", "db", " api ", "cache", "DB", "api"]
    tags = [InternedTag(item) for item in raw]
    same_identity = tags[0] is tags[2] is tags[5]
    stats = InternedTag.pool_stats()
    return build_result(
        task_id="PI-018",
        title=str(EXPERIMENT_META["title"]),
        parameters={"inputs": raw},
        metrics={
            **stats,
            "total_requests": len(raw),
            "identity_match": same_identity,
            "unique_ids": len({id(t) for t in tags}),
        },
        observations=[
            "Six tag requests normalized and resolved to three unique flyweight instances.",
            "Blocking __setattr__ protects shared pooled objects from accidental mutation.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
