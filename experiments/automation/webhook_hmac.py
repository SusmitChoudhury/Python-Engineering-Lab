"""HMAC-SHA256 webhook signature generator and constant-time verifier."""

from __future__ import annotations

import hashlib
import hmac

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-012",
    "title": "HMAC-SHA256 Webhook Signer",
    "category": "automation",
    "problem_statement": (
        "Authenticate incoming webhook payloads against tampering and replay attacks "
        "using timestamped HMAC-SHA256 signatures verified in constant time."
    ),
    "explanation": (
        "Signing '<timestamp>.<raw_body>' binds payload integrity to its send time. "
        "hmac.compare_digest prevents timing side-channel leaks, and checking timestamp "
        "skew rejects replayed requests outside the configured tolerance window."
    ),
    "time_complexity": "O(N) in payload byte length N",
    "space_complexity": "O(1) 32-byte digest output",
    "applications": [
        "GitHub, Stripe, and Slack-style webhook verification",
        "Service-to-service signed callback envelopes",
        "Tamper-evident audit queue messages",
    ],
    "limitations": [
        "Shared secrets must be rotated regularly and stored outside source control.",
        "Replay windows also benefit from deduplicating recent delivery IDs.",
    ],
    "example_input": "secret='whsec_demo', body=b'{\"event\":\"push\"}', timestamp=1700000000",
    "example_output": "valid=True for exact payload; False for tampered body or stale timestamp",
}


def sign_webhook(secret: str, payload: bytes, timestamp: int) -> str:
    """Compute a sha256=<hex> HMAC signature over '<timestamp>.<payload>'."""
    message = f"{timestamp}.".encode("ascii") + payload
    digest = hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def verify_webhook(
    secret: str,
    payload: bytes,
    timestamp: int,
    signature: str,
    *,
    now: int,
    tolerance_seconds: int = 300,
) -> bool:
    """Verify timestamp freshness and constant-time HMAC signature match."""
    if abs(now - timestamp) > tolerance_seconds:
        return False
    expected = sign_webhook(secret, payload, timestamp)
    return hmac.compare_digest(expected, signature)


def run_experiment() -> dict:
    secret = "whsec_local_test_key"
    body = b'{"event":"release.published","tag":"v1.2.0"}'
    ts = 1_700_000_000
    sig = sign_webhook(secret, body, ts)
    valid_ok = verify_webhook(secret, body, ts, sig, now=ts + 45)
    tampered_ok = verify_webhook(secret, body + b" ", ts, sig, now=ts + 45)
    stale_ok = verify_webhook(secret, body, ts, sig, now=ts + 600)
    return build_result(
        task_id="AU-012",
        title=str(EXPERIMENT_META["title"]),
        parameters={"payload_bytes": len(body), "tolerance_seconds": 300},
        metrics={
            "signature_prefix": sig[:20],
            "valid_verified": valid_ok,
            "tampered_rejected": not tampered_ok,
            "stale_rejected": not stale_ok,
        },
        observations=[
            "Constant-time hmac.compare_digest accepted exact payload within the 300s skew window.",
            "Both a single-byte mutation and a 600s stale replay were rejected.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
