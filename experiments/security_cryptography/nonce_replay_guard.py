"""Sliding-window unique nonce replay guard for signed API requests."""

from __future__ import annotations

from collections import deque

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-029",
    "title": "Nonce Replay Window Guard",
    "category": "security_cryptography",
    "problem_statement": (
        "Reject replayed or stale signed requests using a bounded timestamp tolerance "
        "window and O(1) eviction of expired nonces."
    ),
    "explanation": (
        "Accepts a (nonce, timestamp) pair only if |now - timestamp| <= window_s and "
        "nonce has not been seen inside the active window. A FIFO deque paired with a set "
        "purges entries older than (now - window_s) before each validation."
    ),
    "time_complexity": "O(1) amortized per request check",
    "space_complexity": "O(active nonces within window)",
    "applications": [
        "Signed webhook replay protection",
        "Idempotent HMAC API gateways",
        "Distributed challenge-response protocols",
    ],
    "limitations": [
        "Single-node memory set; multi-worker deployments require Redis SET NX EX.",
        "Clock skew beyond window_s causes legitimate requests to be rejected.",
    ],
    "example_input": "fresh nonce, duplicate replay, and stale timestamp (window=60s)",
    "example_output": "fresh=accepted, replay=rejected, stale=rejected",
}


class NonceReplayGuard:
    """Enforces timestamp freshness and one-time nonce uniqueness within a window."""

    def __init__(self, window_seconds: float = 60.0) -> None:
        if window_seconds <= 0:
            raise ValueError("window_seconds must be positive")
        self.window_seconds = window_seconds
        self._seen: set[str] = set()
        self._queue: deque[tuple[float, str]] = deque()

    def _evict(self, now: float) -> None:
        cutoff = now - self.window_seconds
        while self._queue and self._queue[0][0] < cutoff:
            _, old_nonce = self._queue.popleft()
            self._seen.discard(old_nonce)

    def accept(self, nonce: str, request_ts: float, now: float) -> tuple[bool, str]:
        self._evict(now)
        if abs(now - request_ts) > self.window_seconds:
            return False, "stale_timestamp"
        if not nonce or nonce in self._seen:
            return False, "replay_detected"
        self._seen.add(nonce)
        self._queue.append((request_ts, nonce))
        return True, "accepted"

    @property
    def active_count(self) -> int:
        return len(self._seen)


def run_experiment() -> dict:
    guard = NonceReplayGuard(window_seconds=30.0)
    r1 = guard.accept("n-101", request_ts=100.0, now=102.0)
    r2 = guard.accept("n-101", request_ts=100.0, now=103.0)  # replay
    r3 = guard.accept("n-050", request_ts=50.0, now=103.0)   # stale
    r4 = guard.accept("n-102", request_ts=140.0, now=140.0)  # triggers eviction of n-101

    return build_result(
        task_id="SC-029",
        title=str(EXPERIMENT_META["title"]),
        parameters={"window_seconds": 30.0},
        metrics={
            "fresh_accepted": r1[0],
            "replay_reason": r2[1],
            "stale_reason": r3[1],
            "active_nonces_after_eviction": guard.active_count,
            "second_fresh_accepted": r4[0],
        },
        observations=[
            "Duplicate nonce n-101 was rejected immediately inside the active 30s window.",
            "Advancing clock to 140s automatically evicted expired n-101 to bound memory.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
