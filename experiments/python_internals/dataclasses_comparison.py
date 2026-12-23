"""Side-by-side comparison of dataclass, NamedTuple, and TypedDict representations."""

from __future__ import annotations

import sys
from dataclasses import asdict, dataclass
from typing import NamedTuple, TypedDict

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-014",
    "title": "dataclass vs NamedTuple vs TypedDict",
    "category": "python_internals",
    "problem_statement": (
        "Compare memory footprint, mutability, unpacking, equality, and serialization "
        "tradeoffs across Python's three primary structured record constructs."
    ),
    "explanation": (
        "Slotted frozen dataclasses balance readability with low per-instance overhead; "
        "NamedTuple subclasses store fields compactly in C tuple slots and support "
        "sequence unpacking; TypedDict adds zero runtime wrapper cost over plain dicts."
    ),
    "time_complexity": "O(1) field access and construction for a fixed schema",
    "space_complexity": "O(1) per record; NamedTuple and slotted dataclass omit __dict__",
    "applications": [
        "Choosing DTO representations for high-volume event streams",
        "Typing raw JSON payloads without object allocation via TypedDict",
        "Using hashable NamedTuple keys for multi-dimensional caches",
    ],
    "limitations": [
        "sys.getsizeof measures shallow container bytes, not referenced string objects.",
        "TypedDict performs no runtime validation by itself.",
    ],
    "example_input": "500 identical MetricPoint records per construct",
    "example_output": "shallow byte counts, hashability, unpacking, and equality flags",
}


@dataclass(frozen=True, slots=True)
class MetricDataclass:
    service: str
    latency_ms: float
    ok: bool


class MetricNamedTuple(NamedTuple):
    service: str
    latency_ms: float
    ok: bool


class MetricTypedDict(TypedDict):
    service: str
    latency_ms: float
    ok: bool


def compare_record_types(service: str = "auth", latency_ms: float = 12.5, ok: bool = True) -> dict[str, object]:
    dc = MetricDataclass(service, latency_ms, ok)
    nt = MetricNamedTuple(service, latency_ms, ok)
    td: MetricTypedDict = {"service": service, "latency_ms": latency_ms, "ok": ok}

    dc_size = sys.getsizeof(dc)
    nt_size = sys.getsizeof(nt)
    td_size = sys.getsizeof(td)

    return {
        "shallow_bytes": {
            "dataclass_slots": dc_size,
            "namedtuple": nt_size,
            "typeddict": td_size,
        },
        "has_dict": {
            "dataclass_slots": hasattr(dc, "__dict__"),
            "namedtuple": hasattr(nt, "__dict__"),
            "typeddict": hasattr(td, "__dict__"),
        },
        "tuple_unpack_equal": list(nt) == [service, latency_ms, ok],
        "asdict_equal_typeddict": asdict(dc) == td,
        "hashable": {
            "dataclass_slots": isinstance(hash(dc), int),
            "namedtuple": isinstance(hash(nt), int),
            "typeddict": False,
        },
        "cross_eq_namedtuple_tuple": nt == (service, latency_ms, ok),
    }


def run_experiment() -> dict:
    report = compare_record_types()
    sizes = report["shallow_bytes"]
    assert isinstance(sizes, dict)
    smallest = min(sizes, key=lambda k: sizes[k])
    return build_result(
        task_id="PI-014",
        title=str(EXPERIMENT_META["title"]),
        parameters={"fields": ["service", "latency_ms", "ok"]},
        metrics={**report, "smallest_shallow_type": smallest},
        observations=[
            f"{smallest} had the smallest shallow container footprint among the three constructs.",
            "NamedTuple compares equal to plain tuples, whereas frozen dataclasses avoid accidental tuple equality.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
