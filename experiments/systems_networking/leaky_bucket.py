"""Leaky-bucket traffic shaping and rate-limiting queue simulator."""

from __future__ import annotations

from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-011",
    "title": "Leaky-Bucket Traffic Shaper",
    "category": "systems_networking",
    "problem_statement": (
        "Enforce a smooth outbound request rate by buffering bursts in a bounded FIFO bucket "
        "that drains continuously at a fixed leak rate and drops excess arrivals."
    ),
    "explanation": (
        "Before each arrival at timestamp t, the bucket drains (t - last_ts) * leak_rate "
        "units clamped at zero. If level + cost <= capacity, the request is accepted and "
        "queued; otherwise it overflows and is rejected."
    ),
    "time_complexity": "O(1) per arrival event",
    "space_complexity": "O(1) state memory",
    "applications": [
        "API gateway traffic shaping and egress smoothing",
        "Network packet policers preventing downstream bursts",
        "Multi-tenant SaaS quota enforcement",
    ],
    "limitations": [
        "Does not allow sustained bursts above leak_rate once the bucket fills.",
        "Single-instance float accounting requires atomic backing stores in distributed clusters.",
    ],
    "example_input": "capacity=4, leak_rate=1.0/s, burst of 6 packets at t=0",
    "example_output": "accepted=4, dropped=2",
}


class LeakyBucket:
    """Metered leaky bucket rate limiter using caller-supplied monotonic timestamps."""

    def __init__(self, capacity: float, leak_rate: float) -> None:
        if capacity <= 0 or leak_rate <= 0:
            raise ValueError("capacity and leak_rate must be positive")
        self.capacity = float(capacity)
        self.leak_rate = float(leak_rate)
        self.level = 0.0
        self.last_ts: float | None = None
        self.accepted = 0
        self.dropped = 0

    def _leak(self, now: float) -> None:
        if self.last_ts is None:
            self.last_ts = now
            return
        if now < self.last_ts:
            raise ValueError("Timestamps must be non-decreasing")
        elapsed = now - self.last_ts
        self.level = max(0.0, self.level - elapsed * self.leak_rate)
        self.last_ts = now

    def admit(self, now: float, cost: float = 1.0) -> bool:
        if cost <= 0:
            raise ValueError("cost must be positive")
        self._leak(now)
        if self.level + cost <= self.capacity + 1e-12:
            self.level += cost
            self.accepted += 1
            return True
        self.dropped += 1
        return False


def run_experiment() -> dict[str, Any]:
    bucket = LeakyBucket(capacity=4.0, leak_rate=1.0)
    arrivals = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.5, 2.5, 3.0]
    decisions = [bucket.admit(ts) for ts in arrivals]
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"capacity": 4.0, "leak_rate_per_sec": 1.0, "arrivals": arrivals},
        metrics={
            "accepted": bucket.accepted,
            "dropped": bucket.dropped,
            "decisions": decisions,
            "final_level": round(bucket.level, 4),
        },
        observations=[
            "The initial 6-request burst accepted exactly 4 requests and dropped 2 overflows.",
            "Draining at 1 req/s freed capacity for subsequent paced arrivals.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
