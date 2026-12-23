"""Lightweight call spy and interaction assertion helper without heavy mocking."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-020",
    "title": "Spy Verifier",
    "category": "testing_quality",
    "problem_statement": (
        "Wrap any callable with a minimal spy that records call arguments, return values, "
        "and raised exceptions while forwarding execution to the real implementation."
    ),
    "explanation": (
        "Unlike opaque mocks that diverge from production behavior, a spy delegates to "
        "the wrapped callable and captures an immutable log of CallRecord entries for "
        "post-hoc assertions on call count, ordering, and arguments."
    ),
    "time_complexity": "O(1) overhead per call",
    "space_complexity": "O(C) for C recorded calls",
    "applications": [
        "Asserting retry policies invoke downstream handlers exact times",
        "Verifying cache hit behavior skips expensive repository calls",
        "Checking audit loggers receive structured context payloads",
    ],
    "limitations": [
        "Not thread-safe without external locking around the call log.",
        "Holds strong references to arguments and return values until cleared.",
    ],
    "example_input": "Spy wrapping notify(channel, msg) across 3 calls",
    "example_output": "Call count, exact argument sequence assertions, and pass status",
}


@dataclass(frozen=True)
class CallRecord:
    """Captured metadata for a single spied invocation."""

    args: tuple[Any, ...]
    kwargs: dict[str, Any]
    result: Any = None
    error: str | None = None


class CallSpy:
    """Transparent callable wrapper recording invocation history."""

    def __init__(self, target: Callable[..., Any] | None = None) -> None:
        self._target = target
        self.calls: list[CallRecord] = []

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        if self._target is None:
            self.calls.append(CallRecord(args=args, kwargs=dict(kwargs)))
            return None
        try:
            res = self._target(*args, **kwargs)
        except Exception as exc:
            self.calls.append(CallRecord(args=args, kwargs=dict(kwargs), error=type(exc).__name__))
            raise
        self.calls.append(CallRecord(args=args, kwargs=dict(kwargs), result=res))
        return res

    @property
    def call_count(self) -> int:
        return len(self.calls)

    def assert_called_times(self, expected: int) -> None:
        if self.call_count != expected:
            raise AssertionError(f"Expected {expected} calls, observed {self.call_count}")

    def assert_called_with_args(self, *args: Any, **kwargs: Any) -> None:
        matched = any(c.args == args and c.kwargs == kwargs for c in self.calls)
        if not matched:
            raise AssertionError(f"No call matched args={args!r}, kwargs={kwargs!r}")


def run_experiment() -> dict:
    def send_email(recipient: str, subject: str) -> bool:
        return "@" in recipient and bool(subject)

    spy = CallSpy(send_email)
    results = [
        spy("alice@example.com", subject="Welcome"),
        spy("bob@example.com", subject="Digest"),
        spy("invalid", subject="Test"),
    ]
    spy.assert_called_times(3)
    spy.assert_called_with_args("alice@example.com", subject="Welcome")
    ok_calls = sum(1 for c in spy.calls if c.result is True)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"calls": len(results)},
        metrics={
            "call_count": spy.call_count,
            "successful_returns": ok_calls,
            "errors_recorded": sum(1 for c in spy.calls if c.error is not None),
        },
        observations=[
            f"Spy transparently logged {spy.call_count} invocations with {ok_calls} True results.",
            "Exact args/kwargs interaction assertions passed without mutating target behavior.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
