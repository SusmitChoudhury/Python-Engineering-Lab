"""Composable typed data transformation pipeline."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-007",
    "title": "Composable Typed Pipeline",
    "category": "software_architecture",
    "problem_statement": (
        "Chain small pure transformation stages into a reusable, inspectable pipeline "
        "that preserves static typing across stage boundaries."
    ),
    "explanation": (
        "Pipeline[T, U] wraps a callable and exposes .pipe(step) returning Pipeline[T, V]. "
        "Recording stage names yields transparent lineage alongside zero-mutation data flow."
    ),
    "time_complexity": "O(sum of stage costs) per execution",
    "space_complexity": "O(s) for s composed stages",
    "applications": [
        "ETL cleaning, normalization, and feature-extraction pipelines",
        "Text tokenization and parsing step chains",
        "Compiler pass orchestration with explicit stage logs",
    ],
    "limitations": [
        "Pure linear pipelines do not naturally model branching DAGs or fan-out.",
        "Eager stage execution materializes intermediates for large batch inputs.",
    ],
    "example_input": "['  Alice ', 'BOB', '  carol  '] -> strip -> lower -> dedup -> sort",
    "example_output": "['alice', 'bob', 'carol'] with 4 named stages",
}


@dataclass(frozen=True, slots=True)
class Pipeline[T, U]:
    func: Callable[[T], U]
    stages: tuple[str, ...]

    @classmethod
    def start[S](cls, name: str, fn: Callable[[S], U]) -> Pipeline[S, U]:
        return cls(fn, (name,))

    def pipe[V](self, name: str, fn: Callable[[U], V]) -> Pipeline[T, V]:
        prev = self.func
        return Pipeline(lambda value: fn(prev(value)), (*self.stages, name))

    def run(self, value: T) -> U:
        return self.func(value)


def run_experiment() -> dict:
    normalize = (
        Pipeline.start("strip", lambda xs: [s.strip() for s in xs])
        .pipe("lower", lambda xs: [s.lower() for s in xs])
        .pipe("dedup", lambda xs: list(dict.fromkeys(xs)))
        .pipe("sort", sorted)
    )
    raw = ["  Alice ", "BOB", "alice", "  carol  ", "Bob"]
    cleaned = normalize.run(raw)

    return build_result(
        task_id="SA-007",
        title=EXPERIMENT_META["title"],
        parameters={"input_count": len(raw)},
        metrics={
            "stages": list(normalize.stages),
            "output": cleaned,
            "removed_duplicates": len(raw) - len(cleaned),
        },
        observations=[
            "Each .pipe() call returned an immutable Pipeline preserving prior compositions.",
            "Linear stage composition remained pure with zero side effects on the input list.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
