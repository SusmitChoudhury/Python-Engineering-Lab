"""HMAC-SHA256 request signing and timestamp replay-window verification."""

from __future__ import annotations

import hashlib
import hmac
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-002",
    "title": "HMAC-SHA256 Request Signer",
    "category": "security_cryptography",
    "problem_statement": (
        "Authenticate HTTP/webhook requests by signing method, path, timestamp, and body "
        "with HMAC-SHA256 while rejecting tampered payloads and expired replay timestamps."
    ),
    "explanation": (
        "Canonical input concatenates timestamp, uppercase method, path, and SHA-256 body "
        "digest separated by newlines so field boundaries cannot collide. Verification "
        "checks clock skew within max_skew_sec and compares signatures via hmac.compare_digest."
    ),
    "time_complexity": "O(n) over body byte length",
    "space_complexity": "O(1) beyond canonical header buffer",
    "applications": [
        "Webhook delivery verification (Stripe/GitHub pattern)",
        "Service-to-service API request integrity",
        "Signed URL and upload token authentication",
    ],
    "limitations": [
        "Timestamp skew checks alone do not stop replays inside the window without a nonce cache.",
        "Shared symmetric secret requires secure key distribution and rotation.",
    ],
    "example_input": "sign_request(secret, 'POST', '/webhook', b'{}', timestamp=1000)",
    "example_output": "hex HMAC-SHA256 digest; tampered or stale requests fail verification",
}


def canonical_string(method: str, path: str, body: bytes, timestamp: int) -> bytes:
    body_hash = hashlib.sha256(body).hexdigest()
    return f"{timestamp}\n{method.upper()}\n{path}\n{body_hash}".encode()


def sign_request(secret: bytes, method: str, path: str, body: bytes, timestamp: int) -> str:
    msg = canonical_string(method, path, body, timestamp)
    return hmac.new(secret, msg, hashlib.sha256).hexdigest()


def verify_request(
    secret: bytes,
    method: str,
    path: str,
    body: bytes,
    timestamp: int,
    signature: str,
    *,
    now: int,
    max_skew_sec: int = 300,
) -> tuple[bool, str]:
    if abs(now - timestamp) > max_skew_sec:
        return (False, "timestamp_out_of_window")
    expected = sign_request(secret, method, path, body, timestamp)
    if not hmac.compare_digest(expected, signature):
        return (False, "invalid_signature")
    return (True, "ok")


def run_experiment() -> dict[str, Any]:
    secret = b"offline-demo-signing-key-32bytes"
    body = b'{"event":"deploy","id":7}'
    sig = sign_request(secret, "POST", "/hooks/ci", body, timestamp=1000)
    ok = verify_request(secret, "POST", "/hooks/ci", body, 1000, sig, now=1045)
    tampered = verify_request(secret, "POST", "/hooks/ci", b'{"event":"hack"}', 1000, sig, now=1045)
    stale = verify_request(secret, "POST", "/hooks/ci", body, 1000, sig, now=1500)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"max_skew_sec": 300, "signed_timestamp": 1000},
        metrics={
            "signature_prefix": sig[:16],
            "valid_check": {"ok": ok[0], "reason": ok[1]},
            "tampered_check": {"ok": tampered[0], "reason": tampered[1]},
            "stale_check": {"ok": stale[0], "reason": stale[1]},
        },
        observations=[
            "Valid signed webhook passed within the 300-second clock-skew window.",
            "Payload tampering returned invalid_signature and stale timestamp returned timestamp_out_of_window.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
