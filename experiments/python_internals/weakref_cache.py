"""Auto-evicting object cache backed by weakref.WeakValueDictionary."""

from __future__ import annotations

import gc
import weakref
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-023",
    "title": "WeakValueDictionary Auto-Evicting Cache",
    "category": "python_internals",
    "problem_statement": (
        "Share expensive live objects by key without preventing Python's reference "
        "counter and garbage collector from reclaiming entries once callers drop them."
    ),
    "explanation": (
        "WeakValueDictionary stores weak references to cached values. While at least one "
        "strong external reference exists, lookups return the exact same object; once "
        "all strong references disappear, the entry evaporates automatically."
    ),
    "time_complexity": "O(1) average lookup and insertion",
    "space_complexity": "O(L) for L currently live referenced objects",
    "applications": [
        "Canonical entity identity maps in ORMs and parsers",
        "Large loaded asset or buffer caches bound by caller lifetime",
        "Avoiding memory leaks in long-lived plugin registries",
    ],
    "limitations": [
        "Built-in dict, list, tuple, and int cannot be weakly referenced directly.",
        "Without a strong reference held elsewhere, freshly built objects vanish immediately.",
    ],
    "example_input": "cache.get_or_create('asset-1') held then deleted",
    "example_output": "cache_size 1 while live, 0 after del + gc.collect()",
}


class CachedResource:
    """Weak-referenceable heavy resource wrapper."""

    def __init__(self, key: str, payload: str) -> None:
        self.key = key
        self.payload = payload


class WeakObjectCache:
    """Identity cache that releases entries automatically when callers drop references."""

    def __init__(self) -> None:
        self._store: weakref.WeakValueDictionary[str, CachedResource] = weakref.WeakValueDictionary()
        self.created = 0
        self.hits = 0

    def get_or_create(self, key: str, payload: str) -> CachedResource:
        existing = self._store.get(key)
        if existing is not None:
            self.hits += 1
            return existing
        resource = CachedResource(key, payload)
        self._store[key] = resource
        self.created += 1
        return resource

    def __len__(self) -> int:
        return len(self._store)

    def snapshot(self) -> dict[str, Any]:
        return {"live_entries": len(self._store), "created": self.created, "hits": self.hits}


def run_experiment() -> dict:
    cache = WeakObjectCache()
    r1 = cache.get_or_create("model-a", "weights-v1")
    r2 = cache.get_or_create("model-a", "weights-v1")
    r3 = cache.get_or_create("model-b", "weights-v2")
    same_instance = r1 is r2
    size_while_live = len(cache)

    del r1, r2
    gc.collect()
    size_after_drop_a = len(cache)

    del r3
    gc.collect()
    size_after_drop_all = len(cache)

    return build_result(
        task_id="PI-023",
        title=str(EXPERIMENT_META["title"]),
        parameters={"keys": ["model-a", "model-b"]},
        metrics={
            "same_instance_on_hit": same_instance,
            "size_while_live": size_while_live,
            "size_after_drop_a": size_after_drop_a,
            "size_after_drop_all": size_after_drop_all,
            "created": cache.created,
            "hits": cache.hits,
        },
        observations=[
            "Live lookup returned the identical CachedResource object with zero duplication.",
            "Dropping caller references evicted cache entries automatically without manual delete calls.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
