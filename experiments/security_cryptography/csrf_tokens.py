"""Signed nonce CSRF token issuer and session-bound verifier."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-010",
    "title": "Signed CSRF Token Guard",
    "category": "security_cryptography",
    "problem_statement": (
        "Issue stateless, session-bound CSRF tokens combining a CSPRNG nonce, timestamp, "
        "and HMAC-SHA256 tag to block cross-site request forgery without server-side storage."
    ),
    "explanation": (
        "The token format is '<issued_at>.<nonce>.<mac>' where MAC binds the session ID, "
        "issued_at timestamp, and 16-byte random nonce. Verification enforces session binding, "
        "TTL expiration, and constant-time HMAC equality."
    ),
    "time_complexity": "O(1) issue and verify",
    "space_complexity": "O(1) stateless verification",
    "applications": [
        "Cookie-authenticated web forms and SPAs",
        "Stateless double-submit CSRF token hardening",
        "Preventing cross-session token fixation",
    ],
    "limitations": [
        "Requires HTTPS and SameSite cookies for defense-in-depth.",
        "Stateless tokens remain reusable until TTL expiry unless paired with a nonce store.",
    ],
    "example_input": "issue_csrf(secret, 'sess-1', now=1000)",
    "example_output": "accepted for 'sess-1', rejected for 'sess-2' or expired ttl",
}


def _sign(secret: bytes, session_id: str, issued_at: int, nonce: str) -> str:
    msg = f"{session_id}|{issued_at}|{nonce}".encode()
    return hmac.new(secret, msg, hashlib.sha256).hexdigest()


def issue_csrf_token(secret: bytes, session_id: str, *, now: int) -> str:
    nonce = secrets.token_hex(16)
    mac = _sign(secret, session_id, now, nonce)
    return f"{now}.{nonce}.{mac}"


def verify_csrf_token(
    secret: bytes, session_id: str, token: str, *, now: int, ttl_sec: int = 3600
) -> bool:
    parts = token.split(".")
    if len(parts) != 3:
        return False
    ts_str, nonce, mac = parts
    try:
        issued_at = int(ts_str)
    except ValueError:
        return False
    if issued_at > now or now - issued_at > ttl_sec or len(nonce) < 16:
        return False
    expected = _sign(secret, session_id, issued_at, nonce)
    return hmac.compare_digest(expected, mac)


def run_experiment() -> dict[str, Any]:
    secret = b"csrf-demo-hmac-secret-key"
    tok = issue_csrf_token(secret, "sess-alpha", now=1000)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"ttl_sec": 3600, "issued_at": 1000},
        metrics={
            "token_parts": len(tok.split(".")),
            "valid_same_session": verify_csrf_token(secret, "sess-alpha", tok, now=1500),
            "rejected_other_session": not verify_csrf_token(secret, "sess-beta", tok, now=1500),
            "rejected_expired": not verify_csrf_token(secret, "sess-alpha", tok, now=5000),
            "rejected_tampered": not verify_csrf_token(secret, "sess-alpha", tok[:-1] + "0", now=1500),
        },
        observations=[
            "Binding the HMAC to session_id blocked cross-session CSRF token reuse.",
            "Future-dated or expired tokens failed verification immediately.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
