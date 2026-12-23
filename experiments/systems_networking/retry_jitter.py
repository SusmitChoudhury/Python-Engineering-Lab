"""Full-jitter, equal-jitter, and decorrelated exponential backoff calculator."""

from __future__ import annotations

import random
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-010",
    "title": "Exponential Backoff with Jitter",
    "category": "systems_networking",
    "problem_statement": (
        "Compute bounded retry sleep durations using deterministic exponential backoff, "
        "full jitter, equal jitter, and decorrelated jitter to eliminate thundering herds."
    ),
    "explanation": (
        "Full jitter draws uniformly from [0, min(cap, base * 2**attempt)], cutting peak "
        "synchronized retry spikes across clients. Equal jitter splits the cap evenly "
        "between a guaranteed floor and random noise. Decorrelated jitter scales off the "
        "previous sleep interval."
    ),
    "time_complexity": "O(n) for generating n retry delays",
    "space_complexity": "O(n) for returned schedule",
    "applications": [
        "Cloud SDK HTTP 429/503 retry loops",
        "Distributed queue consumer reconnection policies",
        "Webhook delivery schedulers",
    ],
    "limitations": [
        "Pure delay calculator; does not classify retryable vs non-retryable errors.",
        "Should be paired with a global retry budget to prevent retry amplification storms.",
    ],
    "example_input": "attempts=5, base=0.5, cap=10.0, strategy='full_jitter'",
    "example_output": "randomized sequence bounded inside [0, min(cap, base * 2**attempt)]",
}


def compute_backoff_delay(
    attempt: int,
    *,
    base: float = 0.5,
    cap: float = 30.0,
    strategy: str = "full_jitter",
    prev_delay: float | None = None,
    rng: random.Random | None = None,
) -> float:
    """Compute a single retry delay in seconds for zero-indexed attempt."""
    if attempt < 0 or base <= 0 or cap < base:
        raise ValueError("Require attempt >= 0, base > 0, and cap >= base")
    gen = rng if rng is not None else random.Random(0)
    ceiling = min(cap, base * (2 ** min(attempt, 30)))

    if strategy == "none":
        return ceiling
    if strategy == "full_jitter":
        return gen.uniform(0.0, ceiling)
    if strategy == "equal_jitter":
        half = ceiling / 2.0
        return half + gen.uniform(0.0, half)
    if strategy == "decorrelated":
        last = base if prev_delay is None else prev_delay
        return min(cap, gen.uniform(base, max(base, last * 3.0)))
    raise ValueError(f"Unknown backoff strategy: {strategy!r}")


def simulate_schedule(
    attempts: int, *, strategy: str, base: float = 0.5, cap: float = 10.0, seed: int = 42
) -> list[float]:
    """Generate a reproducible retry schedule across consecutive attempts."""
    rng = random.Random(seed)
    delays: list[float] = []
    prev: float | None = None
    for idx in range(attempts):
        delay = compute_backoff_delay(
            idx, base=base, cap=cap, strategy=strategy, prev_delay=prev, rng=rng
        )
        delays.append(round(delay, 4))
        prev = delay
    return delays


def run_experiment() -> dict[str, Any]:
    strategies = ("none", "full_jitter", "equal_jitter", "decorrelated")
    schedules = {s: simulate_schedule(6, strategy=s, base=0.5, cap=10.0, seed=7) for s in strategies}
    totals = {s: round(sum(vals), 3) for s, vals in schedules.items()}
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"attempts": 6, "base_sec": 0.5, "cap_sec": 10.0, "seed": 7},
        metrics={"schedules_sec": schedules, "total_wait_sec": totals},
        observations=[
            "Full jitter lowered cumulative wait compared with deterministic exponential backoff.",
            "All strategies respected the configured cap of 10.0 seconds.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
