"""Sliding-window log rate limiter backed by collections.deque."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-020",
    "title": "Sliding-Window Log Rate Limiter",
    "category": "automation",
    "problem_statement": (
        "Enforce an exact maximum request count inside any rolling time window without "
        "fixed-window boundary bursts that allow double traffic across window edges."
    ),
    "explanation": (
        "A deque records accepted timestamps in chronological order. Before checking a "
        "new request, expired timestamps older than (now - window_seconds) are evicted "
        "from the left in amortized O(1) time, yielding exact rolling quota enforcement."
    ),
    "time_complexity": "O(1) amortized per allow() check",
    "space_complexity": "O(max_requests) timestamps retained inside the window",
    "applications": [
        "Per-user API endpoint throttling with strict SLA windows",
        "Alert-email suppression caps over rolling minutes",
        "Retry budget protection in automation workers",
    ],
    "limitations": [
        "Stores one timestamp per accepted event; very high limits prefer sliding counters.",
        "Single-process deque requires locking for multi-threaded use.",
    ],
    "example_input": "max_requests=3, window_seconds=10.0; requests at t=[0, 4, 8, 9, 10.5]",
    "example_output": "decisions=[True, True, True, False, True]",
}


class SlidingWindowLimiter:
    """Exact rolling-window request limiter with injectable clock."""

    def __init__(
        self,
        *,
        max_requests: int,
        window_seconds: float,
        clock: Callable[[], float] | None = None,
    ) -> None:
        if max_requests <= 0 or window_seconds <= 0:
            raise ValueError("max_requests and window_seconds must be positive")
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._clock = clock or (lambda: 0.0)
        self._timestamps: deque[float] = deque()

    def _evict_expired(self, now: float) -> None:
        cutoff = now - self.window_seconds
        while self._timestamps and self._timestamps[0] <= cutoff:
            self._timestamps.popleft()

    def allow(self) -> bool:
        now = self._clock()
        self._evict_expired(now)
        if len(self._timestamps) >= self.max_requests:
            return False
        self._timestamps.append(now)
        return True

    def active_count(self) -> int:
        self._evict_expired(self._clock())
        return len(self._timestamps)


def run_experiment() -> dict:
    now = {"t": 0.0}
    limiter = SlidingWindowLimiter(max_requests=3, window_seconds=10.0, clock=lambda: now["t"])
    schedule = [0.0, 4.0, 8.0, 9.0, 10.5, 11.0]
    decisions: list[dict[str, float | bool]] = []
    for ts in schedule:
        now["t"] = ts
        decisions.append({"t": ts, "allowed": limiter.allow()})
    return build_result(
        task_id="AU-020",
        title=str(EXPERIMENT_META["title"]),
        parameters={"max_requests": 3, "window_seconds": 10.0, "timestamps": schedule},
        metrics={
            "decisions": decisions,
            "allowed_count": sum(1 for d in decisions if d["allowed"]),
            "active_at_end": limiter.active_count(),
        },
        observations=[
            "Requests at t=9.0 were blocked because 3 calls remained active inside [0, 9].",
            "At t=10.5, the t=0.0 entry expired cleanly and restored exactly one quota slot.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
