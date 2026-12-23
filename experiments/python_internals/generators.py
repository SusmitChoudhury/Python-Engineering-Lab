"""Lazy generator pipelines and coroutine-style running statistics via send()."""

from __future__ import annotations

from collections.abc import Generator, Iterable, Iterator
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-003",
    "title": "Generator Pipelines & Constant Memory",
    "category": "python_internals",
    "problem_statement": (
        "Chain multi-stage data transformations using generator expressions and yield "
        "functions so memory stays O(1) instead of materializing intermediate lists."
    ),
    "explanation": (
        "Each stage suspends execution at yield and resumes only when downstream pulls "
        "the next value. Welford's online variance accumulator implemented as a coroutine "
        "updates mean and variance incrementally via .send() in a single numerically stable pass."
    ),
    "time_complexity": "O(n) streamed across pipeline stages",
    "space_complexity": "O(1) auxiliary state",
    "applications": [
        "Multi-gigabyte log parsing pipelines",
        "Online mean/variance telemetry trackers",
        "Composable ETL filter-map-reduce stages",
    ],
    "limitations": [
        "Generators cannot be rewound or measured with len().",
        "Exceptions deep inside pipelines require careful cleanup with try/finally.",
    ],
    "example_input": "stream 50,000 integers -> filter even -> square -> Welford online stats",
    "example_output": "count=25000, stable running mean & variance in O(1) space",
}


def pipeline_filter_square(source: Iterable[int], *, divisor: int = 2) -> Iterator[int]:
    for val in source:
        if val % divisor == 0:
            yield val * val


def take(n: int, source: Iterable[Any]) -> list[Any]:
    out: list[Any] = []
    for item in source:
        if len(out) >= n:
            break
        out.append(item)
    return out


def welford_accumulator() -> Generator[dict[str, float], float | None, None]:
    """Coroutine computing exact numerically stable count, mean, and sample variance."""
    count = 0
    mean = 0.0
    m2 = 0.0
    snapshot = {"count": 0.0, "mean": 0.0, "variance": 0.0}
    while True:
        x = yield snapshot
        if x is None:
            continue
        count += 1
        delta = x - mean
        mean += delta / count
        delta2 = x - mean
        m2 += delta * delta2
        var = (m2 / (count - 1)) if count > 1 else 0.0
        snapshot = {"count": float(count), "mean": mean, "variance": var}


def run_experiment() -> dict:
    acc = welford_accumulator()
    next(acc)  # prime coroutine
    stats: dict[str, float] = {}
    total_stream = 20_000
    for val in pipeline_filter_square(range(total_stream), divisor=4):
        stats = acc.send(float(val))
    acc.close()

    return build_result(
        task_id="PI-003",
        title=EXPERIMENT_META["title"],
        parameters={"stream_size": total_stream, "divisor": 4},
        metrics={
            "values_processed": int(stats["count"]),
            "online_mean": round(stats["mean"], 2),
            "online_variance": round(stats["variance"], 2),
            "first_five_squared": take(5, pipeline_filter_square(range(20), divisor=4)),
        },
        observations=[
            "Generator chaining streamed 20,000 candidates into Welford statistics with zero intermediate list allocation.",
            "Coroutine state updates mean and M2 in O(1) space with strong numerical stability.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
