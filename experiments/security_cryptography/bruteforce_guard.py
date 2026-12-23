"""Brute-force login throttling with exponential backoff lockouts."""

from __future__ import annotations

from dataclasses import dataclass

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-027",
    "title": "Exponential Lockout Brute-Force Guard",
    "category": "security_cryptography",
    "problem_statement": (
        "Mitigate credential-stuffing and brute-force authentication attempts by enforcing "
        "deterministic exponential lockout windows after consecutive failures."
    ),
    "explanation": (
        "Tracks failed attempt counts per (username, ip) key using an injected monotonic clock. "
        "Once failures reach threshold, subsequent logins are blocked for base_lockout * 2^(excess) "
        "seconds capped at max_lockout. Successful authentication clears the failure counter."
    ),
    "time_complexity": "O(1) per authentication check",
    "space_complexity": "O(active tracked keys)",
    "applications": [
        "API login and token-exchange endpoints",
        "SSH/VPN gateway rate protection",
        "Admin OTP verification throttling",
    ],
    "limitations": [
        "In-memory state is per-process; distributed services require Redis or shared storage.",
        "Pure IP keying can affect users behind shared NAT gateways.",
    ],
    "example_input": "5 failed attempts then retry before and after lockout expiry",
    "example_output": "locked after threshold, unblocked after backoff window",
}


@dataclass
class _AttemptState:
    failures: int = 0
    locked_until: float = 0.0


class BruteForceGuard:
    """Tracks consecutive login failures and enforces exponential backoff lockouts."""

    def __init__(
        self,
        *,
        threshold: int = 3,
        base_lockout_s: float = 5.0,
        max_lockout_s: float = 300.0,
    ) -> None:
        self.threshold = threshold
        self.base_lockout_s = base_lockout_s
        self.max_lockout_s = max_lockout_s
        self._records: dict[str, _AttemptState] = {}

    def is_allowed(self, key: str, now: float) -> tuple[bool, float]:
        state = self._records.get(key)
        if state is None or now >= state.locked_until:
            return True, 0.0
        return False, round(state.locked_until - now, 2)

    def record_failure(self, key: str, now: float) -> float:
        state = self._records.setdefault(key, _AttemptState())
        state.failures += 1
        if state.failures >= self.threshold:
            exponent = state.failures - self.threshold
            duration = min(self.max_lockout_s, self.base_lockout_s * (2**exponent))
            state.locked_until = now + duration
            return duration
        return 0.0

    def record_success(self, key: str) -> None:
        self._records.pop(key, None)


def run_experiment() -> dict:
    guard = BruteForceGuard(threshold=3, base_lockout_s=10.0, max_lockout_s=160.0)
    key = "alice:198.51.100.7"
    lock_durations = [guard.record_failure(key, now=float(i)) for i in range(5)]
    allowed_during, remaining = guard.is_allowed(key, now=20.0)
    allowed_after, _ = guard.is_allowed(key, now=50.0)
    guard.record_success(key)
    allowed_reset, _ = guard.is_allowed(key, now=51.0)

    return build_result(
        task_id="SC-027",
        title=str(EXPERIMENT_META["title"]),
        parameters={"threshold": 3, "base_lockout_s": 10.0, "failures": 5},
        metrics={
            "lock_durations_s": lock_durations,
            "blocked_during_lockout": not allowed_during,
            "remaining_lockout_s": remaining,
            "allowed_after_expiry": allowed_after,
            "reset_on_success": allowed_reset,
        },
        observations=[
            "First two failures incurred zero lockout; failures 3-5 escalated 10s -> 20s -> 40s.",
            "Successful authentication cleared failure history cleanly.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
