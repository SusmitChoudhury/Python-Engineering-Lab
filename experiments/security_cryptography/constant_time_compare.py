"""Timing-safe secret comparison using stdlib hmac.compare_digest."""

from __future__ import annotations

import hmac
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-001",
    "title": "Constant-Time Comparison",
    "category": "security_cryptography",
    "problem_statement": (
        "Compare authentication secrets, MAC tags, and API tokens without leaking "
        "matching prefix length through short-circuit string equality timing side channels."
    ),
    "explanation": (
        "Standard Python equality exits at the first differing byte. Encoding inputs as "
        "UTF-8 bytes and delegating to hmac.compare_digest scans the full length when "
        "sizes match, returning a strict boolean without prefix-dependent early return."
    ),
    "time_complexity": "O(n) independent of first mismatch position",
    "space_complexity": "O(n) when encoding strings to UTF-8 bytes",
    "applications": [
        "Verifying webhook HMAC signatures",
        "Comparing bearer API tokens and CSRF nonces",
        "Checking derived password hash digests",
    ],
    "limitations": [
        "Python runtime interpreter noise cannot guarantee hardware-level side-channel silence.",
        "Input length differences may still leak when comparing unequal-length secrets directly.",
    ],
    "example_input": "constant_time_equal('secret-token-1', 'secret-token-2')",
    "example_output": "False (verified via hmac.compare_digest)",
}


def constant_time_equal(actual: str | bytes, expected: str | bytes) -> bool:
    """Return True iff actual and expected match using hmac.compare_digest."""
    lhs = actual.encode("utf-8") if isinstance(actual, str) else actual
    rhs = expected.encode("utf-8") if isinstance(expected, str) else expected
    return hmac.compare_digest(lhs, rhs)


def verify_token_in_set(candidate: str, valid_tokens: list[str]) -> bool:
    """Check candidate against every valid token without short-circuiting."""
    matched = False
    for token in valid_tokens:
        if constant_time_equal(candidate, token):
            matched = True
    return matched


def run_experiment() -> dict[str, Any]:
    token = "tok_9f2a8c7e1b3d4a5f"
    candidates = [token, "tok_9f2a8c7e1b3d4a50", "different", ""]
    checks = {f"case_{i}": constant_time_equal(c, token) for i, c in enumerate(candidates)}
    set_hit = verify_token_in_set("tok_beta", ["tok_alpha", "tok_beta", "tok_gamma"])
    set_miss = verify_token_in_set("tok_delta", ["tok_alpha", "tok_beta", "tok_gamma"])
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"candidate_count": len(candidates)},
        metrics={
            "pair_checks": checks,
            "set_hit": set_hit,
            "set_miss": set_miss,
        },
        observations=[
            "Exact token returned True while near-miss and empty strings returned False.",
            "Set verification iterated through all configured tokens instead of early returning.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
