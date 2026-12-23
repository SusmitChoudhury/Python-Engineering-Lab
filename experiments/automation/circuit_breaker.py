"""Three-state circuit breaker (closed, open, half-open) with deterministic clock."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-011",
    "title": "Circuit Breaker State Machine",
    "category": "automation",
    "problem_statement": (
        "Stop cascading failures against degraded downstream dependencies by failing "
        "fast after repeated errors and probing recovery cautiously after a cooldown."
    ),
    "explanation": (
        "A circuit breaker starts CLOSED, counts consecutive failures, transitions to "
        "OPEN at failure_threshold to short-circuit calls, moves to HALF_OPEN after "
        "recovery_timeout, and closes again once a probe succeeds."
    ),
    "time_complexity": "O(1) state check and transition per guarded call",
    "space_complexity": "O(1) counters and state timestamp",
    "applications": [
        "Resilient HTTP/gRPC microservice client wrappers",
        "Automated webhook dispatchers isolating failing endpoints",
        "Database pool protection during transient outages",
    ],
    "limitations": [
        "Single-process state; distributed fleets need shared state or per-node budgets.",
        "Consecutive-failure thresholds react slower than sliding error-rate percentages.",
    ],
    "example_input": "failure_threshold=2, recovery_timeout=10.0, simulated outage then recovery",
    "example_output": "closed -> open (fast-fail) -> half_open (probe) -> closed",
}


class CircuitOpenError(RuntimeError):
    """Raised when a call is rejected while the circuit breaker is open."""


class CircuitBreaker:
    """Deterministic closed/open/half-open circuit breaker."""

    def __init__(
        self,
        *,
        failure_threshold: int = 3,
        recovery_timeout: float = 30.0,
        clock: Callable[[], float] | None = None,
    ) -> None:
        if failure_threshold <= 0 or recovery_timeout < 0:
            raise ValueError("failure_threshold must be > 0 and recovery_timeout >= 0")
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self._clock = clock or (lambda: 0.0)
        self._state = "closed"
        self._failures = 0
        self._opened_at = 0.0

    @property
    def state(self) -> str:
        if self._state == "open" and (self._clock() - self._opened_at) >= self.recovery_timeout:
            self._state = "half_open"
        return self._state

    def call[T](self, func: Callable[..., T], *args: Any, **kwargs: Any) -> T:
        current = self.state
        if current == "open":
            raise CircuitOpenError("circuit breaker is open")
        try:
            result = func(*args, **kwargs)
        except Exception:
            self._failures += 1
            if current == "half_open" or self._failures >= self.failure_threshold:
                self._state = "open"
                self._opened_at = self._clock()
            raise
        self._failures = 0
        self._state = "closed"
        return result


def run_experiment() -> dict:
    now = {"t": 0.0}
    breaker = CircuitBreaker(failure_threshold=2, recovery_timeout=10.0, clock=lambda: now["t"])
    transitions: list[str] = [breaker.state]
    fast_failed = False

    def fail() -> str:
        raise ConnectionError("upstream down")

    for _ in range(2):
        try:
            breaker.call(fail)
        except ConnectionError:
            transitions.append(breaker.state)

    try:
        breaker.call(lambda: "ok")
    except CircuitOpenError:
        fast_failed = True

    now["t"] = 10.0
    transitions.append(breaker.state)
    recovered = breaker.call(lambda: "recovered")
    transitions.append(breaker.state)

    return build_result(
        task_id="AU-011",
        title=str(EXPERIMENT_META["title"]),
        parameters={"failure_threshold": 2, "recovery_timeout": 10.0},
        metrics={
            "transitions": transitions,
            "fast_failed_while_open": fast_failed,
            "recovered_response": recovered,
            "final_state": breaker.state,
        },
        observations=[
            "Two consecutive errors tripped the breaker from closed to open.",
            "After the 10s cooldown elapsed, a single successful probe restored closed state.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
