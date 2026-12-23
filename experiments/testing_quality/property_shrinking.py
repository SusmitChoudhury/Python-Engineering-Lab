"""Property-based random testing with deterministic counterexample shrinking."""

from __future__ import annotations

import random
from collections.abc import Callable

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-001",
    "title": "Property Shrinking",
    "category": "testing_quality",
    "problem_statement": (
        "Discover failing inputs for a boolean property via seeded random generation, "
        "then shrink the counterexample to a minimal reproducible witness."
    ),
    "explanation": (
        "Random testing exposes edge cases that hand-written examples miss, but raw "
        "counterexamples are often noisy. Delta-shrinking iteratively halves failing "
        "integers or trims failing lists while preserving failure until reaching a "
        "locally minimal input."
    ),
    "time_complexity": "O(trials + shrink_steps)",
    "space_complexity": "O(n) for candidate input copy",
    "applications": [
        "Minimal bug reproduction for parser or numeric routines",
        "Automated invariant checking across refactored libraries",
        "Regression test synthesis from shrunk witnesses",
    ],
    "limitations": [
        "Shrinking finds a local minimum, not guaranteed globally smallest.",
        "Flaky or non-deterministic predicates can confuse the shrinker.",
    ],
    "example_input": "Property sum(xs) < 100 over random integer lists, seed=42",
    "example_output": "Failing list shrunk to minimal violating sublist",
}


def shrink_list(values: list[int], predicate: Callable[[list[int]], bool]) -> tuple[list[int], int]:
    """Shrink a failing integer list while keeping predicate(candidate) False."""
    current = list(values)
    steps = 0
    changed = True
    while changed:
        changed = False
        # Try removing slices from the front or back first
        if len(current) > 1:
            mid = len(current) // 2
            for candidate in (current[:mid], current[mid:]):
                steps += 1
                if not predicate(candidate):
                    current = candidate
                    changed = True
                    break
            if changed:
                continue
        # Try dropping single elements
        for idx in range(len(current)):
            candidate = current[:idx] + current[idx + 1 :]
            steps += 1
            if not predicate(candidate):
                current = candidate
                changed = True
                break
        if changed:
            continue
        # Try halving individual element magnitudes toward zero
        for idx, val in enumerate(current):
            if val == 0:
                continue
            target = val // 2 if val > 0 else -((-val) // 2)
            candidate = list(current)
            candidate[idx] = target
            steps += 1
            if not predicate(candidate):
                current = candidate
                changed = True
                break
    return current, steps


def find_counterexample[T](
    generator: Callable[[random.Random], T],
    predicate: Callable[[T], bool],
    *,
    trials: int = 200,
    seed: int = 42,
) -> tuple[T | None, int]:
    """Run seeded trials and return the first counterexample and attempt index."""
    rng = random.Random(seed)
    for attempt in range(1, trials + 1):
        sample = generator(rng)
        if not predicate(sample):
            return sample, attempt
    return None, trials


def run_experiment() -> dict:
    def gen_list(rng: random.Random) -> list[int]:
        length = rng.randint(1, 15)
        return [rng.randint(-10, 40) for _ in range(length)]

    def property_fn(xs: list[int]) -> bool:
        return sum(xs) < 100

    raw, attempts = find_counterexample(gen_list, property_fn, trials=200, seed=42)
    assert raw is not None
    shrunk, steps = shrink_list(raw, property_fn)

    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"trials": 200, "seed": 42, "threshold": 100},
        metrics={
            "attempts_to_fail": attempts,
            "raw_length": len(raw),
            "shrunk_length": len(shrunk),
            "raw_sum": sum(raw),
            "shrunk_sum": sum(shrunk),
            "shrink_steps": steps,
        },
        observations=[
            f"Found counterexample on trial {attempts} with length {len(raw)} (sum={sum(raw)}).",
            f"Shrunk counterexample to length {len(shrunk)} (sum={sum(shrunk)}) in {steps} checks.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
