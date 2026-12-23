"""Token-bucket rate limiter driven by a deterministic injectable clock."""

from __future__ import annotations

from collections.abc import Callable

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-019",
    "title": "Token-Bucket Rate Limiter",
    "category": "automation",
    "problem_statement": (
        "Smooth bursty outbound API requests to a steady refill rate while still "
        "allowing short controlled bursts up to bucket capacity."
    ),
    "explanation": (
        "A token bucket accrues tokens continuously at refill_rate per second capped at "
        "capacity. Each request consumes cost tokens if available or is rejected immediately; "
        "injecting a clock callable makes timing tests instant and deterministic."
    ),
    "time_complexity": "O(1) refill and token consumption per request",
    "space_complexity": "O(1) scalar token count and timestamp per bucket",
    "applications": [
        "Outbound API client pacing under provider quotas",
        "Webhook fan-out throttling per destination domain",
        "Traffic shaping inside async ingestion workers",
    ],
    "limitations": [
        "Not thread-safe without wrapping acquire() in a lock.",
        "Distributed rate limits require an atomic shared store such as Redis.",
    ],
    "example_input": "capacity=3, refill_rate=1.0/s; 4 immediate calls then +1.5s wait",
    "example_output": "decisions=[True, True, True, False, True]",
}


class TokenBucket:
    """Deterministic O(1) token-bucket rate limiter."""

    def __init__(
        self,
        *,
        capacity: float,
        refill_rate: float,
        clock: Callable[[], float] | None = None,
    ) -> None:
        if capacity <= 0 or refill_rate <= 0:
            raise ValueError("capacity and refill_rate must be positive")
        self.capacity = float(capacity)
        self.refill_rate = float(refill_rate)
        self._clock = clock or (lambda: 0.0)
        self._tokens = float(capacity)
        self._last_refill = self._clock()

    def _refill(self) -> None:
        now = self._clock()
        elapsed = max(0.0, now - self._last_refill)
        self._tokens = min(self.capacity, self._tokens + elapsed * self.refill_rate)
        self._last_refill = now

    def allow(self, cost: float = 1.0) -> bool:
        if cost <= 0:
            raise ValueError("cost must be positive")
        self._refill()
        if self._tokens >= cost:
            self._tokens -= cost
            return True
        return False

    @property
    def available_tokens(self) -> float:
        self._refill()
        return round(self._tokens, 4)


def run_experiment() -> dict:
    now = {"t": 0.0}
    bucket = TokenBucket(capacity=3, refill_rate=1.0, clock=lambda: now["t"])
    burst = [bucket.allow() for _ in range(4)]
    now["t"] = 1.5
    after_wait = [bucket.allow(), bucket.allow()]
    return build_result(
        task_id="AU-019",
        title=str(EXPERIMENT_META["title"]),
        parameters={"capacity": 3, "refill_rate_per_s": 1.0, "wait_s": 1.5},
        metrics={
            "burst_decisions": burst,
            "after_wait_decisions": after_wait,
            "remaining_tokens": bucket.available_tokens,
        },
        observations=[
            "Bucket absorbed a burst of 3 requests immediately and rejected the 4th.",
            "Advancing the deterministic clock by 1.5s refilled 1.5 tokens, allowing 1 of 2 retries.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
