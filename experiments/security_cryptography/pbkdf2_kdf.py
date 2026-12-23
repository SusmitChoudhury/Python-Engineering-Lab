"""Salted PBKDF2-HMAC-SHA256 password hashing and key derivation."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-003",
    "title": "PBKDF2-HMAC-SHA256 KDF",
    "category": "security_cryptography",
    "problem_statement": (
        "Derive fixed-length keys and salted password verifiers using PBKDF2-HMAC-SHA256 "
        "and verify passwords in constant time without storing plaintext credentials."
    ),
    "explanation": (
        "Each password hash pairs a fresh 16-byte CSPRNG salt from secrets.token_bytes "
        "with an iteration count and 32-byte digest from hashlib.pbkdf2_hmac. Encoding "
        "parameters in a self-describing string lets verification upgrade iterations over time."
    ),
    "time_complexity": "O(iterations) per derivation",
    "space_complexity": "O(dklen) derived key bytes",
    "applications": [
        "Offline password verifier storage",
        "Deriving symmetric encryption keys from passphrases",
        "FIPS-compatible key stretching with Python stdlib",
    ],
    "limitations": [
        "Demo uses 12,000 iterations for fast runtime; production requires much higher counts (e.g. 600k+) or Argon2id.",
        "PBKDF2 is CPU-hard rather than memory-hard against GPU/ASIC cracking.",
    ],
    "example_input": "hash_password('correct horse battery staple', iterations=12000)",
    "example_output": "pbkdf2_sha256$12000$<salt_b64>$<hash_b64>",
}


def derive_key(
    password: str, salt: bytes, *, iterations: int = 12_000, dklen: int = 32
) -> bytes:
    if iterations < 1000:
        raise ValueError("iterations must be >= 1000")
    if len(salt) < 8:
        raise ValueError("salt must be at least 8 bytes")
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations, dklen=dklen)


def hash_password(password: str, *, iterations: int = 12_000) -> str:
    salt = secrets.token_bytes(16)
    digest = derive_key(password, salt, iterations=iterations)
    salt_b64 = base64.urlsafe_b64encode(salt).decode("ascii")
    hash_b64 = base64.urlsafe_b64encode(digest).decode("ascii")
    return f"pbkdf2_sha256${iterations}${salt_b64}${hash_b64}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        algo, iter_str, salt_b64, hash_b64 = encoded.split("$")
        if algo != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
        salt = base64.urlsafe_b64decode(salt_b64.encode("ascii"))
        expected = base64.urlsafe_b64decode(hash_b64.encode("ascii"))
    except (ValueError, TypeError):
        return False
    actual = derive_key(password, salt, iterations=iterations, dklen=len(expected))
    return hmac.compare_digest(actual, expected)


def run_experiment() -> dict[str, Any]:
    pw = "correct-horse-battery-staple"
    h1 = hash_password(pw, iterations=12_000)
    h2 = hash_password(pw, iterations=12_000)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"iterations": 12_000, "salt_bytes": 16, "dklen": 32},
        metrics={
            "salts_unique": h1 != h2,
            "valid_password_ok": verify_password(pw, h1),
            "wrong_password_ok": verify_password("wrong-password", h1),
            "record_prefix": h1.rsplit("$", 1)[0][:36],
        },
        observations=[
            "Hashing the same password twice produced distinct salted digests.",
            "Verification succeeded for the matching password and rejected a wrong candidate.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
