"""RFC 6238 TOTP (Time-based One-Time Password) generator and verifier."""

from __future__ import annotations

import base64
import hashlib
import hmac
import struct
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-008",
    "title": "RFC 6238 TOTP Authenticator",
    "category": "security_cryptography",
    "problem_statement": (
        "Generate and verify 6-digit (or 8-digit) RFC 6238 TOTP codes derived from a "
        "Base32 shared secret and Unix time step with bounded clock-skew tolerance."
    ),
    "explanation": (
        "HOTP computes HMAC over an 8-byte big-endian counter, applies dynamic truncation "
        "using the low nibble of the last byte, masks the sign bit, and reduces modulo "
        "10**digits. TOTP passes counter = floor(unix_time / period). Verification checks "
        "[-window, +window] steps using hmac.compare_digest."
    ),
    "time_complexity": "O(window) HMAC calls per verification",
    "space_complexity": "O(1) auxiliary space",
    "applications": [
        "Offline 2FA authenticator verification",
        "RFC 6238 compliance test harnesses",
        "Hardware/software OTP token provisioning",
    ],
    "limitations": [
        "Verification alone does not block replay of the same code within one time step.",
        "Shared Base32 seeds must be stored encrypted at rest in production.",
    ],
    "example_input": "RFC 6238 SHA-1 test seed at timestamp=59 (8 digits)",
    "example_output": "'94287082'",
}


def generate_hotp(secret: bytes, counter: int, *, digits: int = 6, algo: str = "sha1") -> str:
    if counter < 0 or not 6 <= digits <= 8:
        raise ValueError("Require counter >= 0 and digits in [6, 8]")
    msg = struct.pack(">Q", counter)
    digest = hmac.new(secret, msg, getattr(hashlib, algo)).digest()
    offset = digest[-1] & 0x0F
    code_int = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return str(code_int % (10**digits)).zfill(digits)


def generate_totp(
    secret: bytes, timestamp: int, *, period: int = 30, digits: int = 6, algo: str = "sha1"
) -> str:
    return generate_hotp(secret, timestamp // period, digits=digits, algo=algo)


def verify_totp(
    secret: bytes,
    code: str,
    timestamp: int,
    *,
    period: int = 30,
    digits: int = 6,
    window: int = 1,
    algo: str = "sha1",
) -> bool:
    matched = False
    base_step = timestamp // period
    for delta in range(-window, window + 1):
        step = base_step + delta
        if step < 0:
            continue
        expected = generate_hotp(secret, step, digits=digits, algo=algo)
        if hmac.compare_digest(expected, code.strip()):
            matched = True
    return matched


def run_experiment() -> dict[str, Any]:
    # Official RFC 6238 Appendix B SHA-1 test secret ("12345678901234567890").
    rfc_secret = b"12345678901234567890"
    rfc_code_59 = generate_totp(rfc_secret, 59, digits=8)
    b32_secret = base64.b32encode(b"offline-totp-secret!").decode("ascii")
    raw_secret = base64.b32decode(b32_secret)
    code_t1000 = generate_totp(raw_secret, 1000)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"period_sec": 30, "skew_window": 1},
        metrics={
            "rfc6238_t59_8digit": rfc_code_59,
            "matches_rfc_vector": rfc_code_59 == "94287082",
            "verify_current_step": verify_totp(raw_secret, code_t1000, 1000),
            "verify_adjacent_step": verify_totp(raw_secret, code_t1000, 1030),
            "verify_expired_step": verify_totp(raw_secret, code_t1000, 1090),
        },
        observations=[
            "Dynamic truncation reproduced the official RFC 6238 test vector '94287082'.",
            "Window=1 accepted adjacent step skew while rejecting stale codes two steps later.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
