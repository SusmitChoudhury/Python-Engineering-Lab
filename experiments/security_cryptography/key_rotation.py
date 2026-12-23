"""Versioned multi-key envelope encryption and zero-downtime key rotation sim."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-018",
    "title": "Versioned Key Rotation Simulator",
    "category": "security_cryptography",
    "problem_statement": (
        "Demonstrate seamless cryptographic key rotation using versioned key IDs (kid), "
        "per-message random nonces, authenticated stream envelopes, and lazy re-encryption."
    ),
    "explanation": (
        "Each envelope records (kid, nonce, ciphertext, HMAC-SHA256 tag). A keyring keeps "
        "one active encryption key alongside older decryption-only keys so existing data "
        "remains readable during rotation and can be re-wrapped under the latest kid."
    ),
    "time_complexity": "O(n) seal/open/rotate over message byte length",
    "space_complexity": "O(n + K) envelope bytes and K keyring entries",
    "applications": [
        "KMS envelope encryption and key lifecycle drills",
        "Zero-downtime secret/token signing key rotation",
        "Background re-encryption migrations",
    ],
    "limitations": [
        "EDUCATIONAL stream cipher (SHA-256 CTR + HMAC-SHA256) - use AES-GCM/ChaCha20-Poly1305 in production.",
        "In-memory keyring omits HSM/KMS access control and audit logging.",
    ],
    "example_input": "seal with kid='k1', rotate active to 'k2', decrypt old & re-wrap to 'k2'",
    "example_output": "payload intact across key retirement of 'k1'",
}


def _keystream(enc_key: bytes, nonce: bytes, length: int) -> bytes:
    blocks = bytearray()
    counter = 0
    while len(blocks) < length:
        blocks.extend(hashlib.sha256(enc_key + nonce + counter.to_bytes(4, "big")).digest())
        counter += 1
    return bytes(blocks[:length])


def _subkeys(master: bytes) -> tuple[bytes, bytes]:
    enc = hmac.new(master, b"enc", hashlib.sha256).digest()
    mac = hmac.new(master, b"mac", hashlib.sha256).digest()
    return (enc, mac)


class KeyRing:
    """Versioned multi-key Encrypt-then-MAC envelope keyring."""

    def __init__(self, initial_kid: str, initial_key: bytes) -> None:
        self._keys: dict[str, bytes] = {initial_kid: initial_key}
        self.active_kid = initial_kid

    def rotate(self, new_kid: str, new_key: bytes) -> None:
        self._keys[new_kid] = new_key
        self.active_kid = new_kid

    def retire(self, kid: str) -> None:
        if kid == self.active_kid:
            raise ValueError("Cannot retire the active key")
        self._keys.pop(kid, None)

    def seal(self, plaintext: bytes, *, kid: str | None = None) -> str:
        chosen = kid or self.active_kid
        enc_key, mac_key = _subkeys(self._keys[chosen])
        nonce = secrets.token_bytes(16)
        ks = _keystream(enc_key, nonce, len(plaintext))
        ct = bytes(p ^ k for p, k in zip(plaintext, ks, strict=True))
        tag = hmac.new(mac_key, chosen.encode("utf-8") + nonce + ct, hashlib.sha256).digest()
        return ":".join(
            [
                chosen,
                base64.urlsafe_b64encode(nonce).decode("ascii"),
                base64.urlsafe_b64encode(ct).decode("ascii"),
                base64.urlsafe_b64encode(tag).decode("ascii"),
            ]
        )

    def open(self, envelope: str) -> tuple[bytes, str]:
        kid, n_b64, c_b64, t_b64 = envelope.split(":")
        if kid not in self._keys:
            raise KeyError(f"Unknown or retired key id: {kid}")
        enc_key, mac_key = _subkeys(self._keys[kid])
        nonce = base64.urlsafe_b64decode(n_b64.encode("ascii"))
        ct = base64.urlsafe_b64decode(c_b64.encode("ascii"))
        tag = base64.urlsafe_b64decode(t_b64.encode("ascii"))
        expected = hmac.new(mac_key, kid.encode("utf-8") + nonce + ct, hashlib.sha256).digest()
        if not hmac.compare_digest(expected, tag):
            raise ValueError("Envelope authentication tag mismatch")
        ks = _keystream(enc_key, nonce, len(ct))
        return (bytes(c ^ k for c, k in zip(ct, ks, strict=True)), kid)

    def rewrap(self, envelope: str) -> str:
        plaintext, _ = self.open(envelope)
        return self.seal(plaintext, kid=self.active_kid)


def run_experiment() -> dict[str, Any]:
    ring = KeyRing("k1", secrets.token_bytes(32))
    env_k1 = ring.seal(b"customer-api-secret-42")
    ring.rotate("k2", secrets.token_bytes(32))
    pt_old, old_kid = ring.open(env_k1)
    env_k2 = ring.rewrap(env_k1)
    ring.retire("k1")
    old_blocked = False
    try:
        ring.open(env_k1)
    except KeyError:
        old_blocked = True
    pt_new, new_kid = ring.open(env_k2)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"rotation_path": ["k1", "k2"]},
        metrics={
            "read_under_old_kid": old_kid,
            "rewrapped_kid": new_kid,
            "payload_preserved": pt_old == pt_new == b"customer-api-secret-42",
            "retired_k1_rejected": old_blocked,
        },
        observations=[
            "Old k1 envelopes decrypted cleanly during the dual-key overlap window.",
            "After re-wrapping to k2 and retiring k1, only k2 envelopes remained valid.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
