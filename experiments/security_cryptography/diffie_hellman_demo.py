"""Educational modular Diffie-Hellman key exchange demonstration."""

from __future__ import annotations

import hashlib
import secrets
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-020",
    "title": "Diffie-Hellman Demo (Educational)",
    "category": "security_cryptography",
    "problem_statement": (
        "Demonstrate how two parties derive the same shared secret over an untrusted "
        "channel using modular exponentiation g^a mod p and g^b mod p."
    ),
    "explanation": (
        "Alice sends A = g^a mod p and Bob sends B = g^b mod p. Each computes the shared "
        "value B^a mod p == A^b mod p == g^(ab) mod p, then passes the integer through "
        "SHA-256 as a toy key-derivation step."
    ),
    "time_complexity": "O(log p) modular exponentiations",
    "space_complexity": "O(log p) big-integer storage",
    "applications": [
        "Teaching asymmetric key agreement fundamentals",
        "Illustrating forward secrecy concepts",
        "Demonstrating discrete-log symmetry",
    ],
    "limitations": [
        "EDUCATIONAL ONLY - NOT for production cryptography; uses a small 128-bit safe prime and lacks authentication (vulnerable to MITM).",
        "Real deployments must use X25519 or >=2048-bit RFC 3526 groups with TLS/signed handshakes.",
    ],
    "example_input": "safe prime p (small demo), generator g=2, Alice/Bob private exponents",
    "example_output": "matching derived SHA-256 session keys",
}

# Small educational prime (NOT secure for production use).
DEMO_PRIME = 0xFFFFFFFB * 0x100000000 + 1  # placeholder overridden below
# Use a well-known verified 61-bit Mersenne prime 2^61 - 1 with primitive root g=37 for instant educational demo.
DEMO_P = (1 << 61) - 1
DEMO_G = 37


def generate_keypair(prime: int = DEMO_P, generator: int = DEMO_G) -> tuple[int, int]:
    priv = secrets.randbelow(prime - 3) + 2
    pub = pow(generator, priv, prime)
    return (priv, pub)


def compute_shared_key(peer_pub: int, own_priv: int, prime: int = DEMO_P) -> str:
    if not (1 < peer_pub < prime - 1):
        raise ValueError("Invalid peer public key")
    shared_int = pow(peer_pub, own_priv, prime)
    size = (prime.bit_length() + 7) // 8
    return hashlib.sha256(shared_int.to_bytes(size, "big")).hexdigest()


def run_experiment() -> dict[str, Any]:
    alice_priv, alice_pub = generate_keypair()
    bob_priv, bob_pub = generate_keypair()
    alice_key = compute_shared_key(bob_pub, alice_priv)
    bob_key = compute_shared_key(alice_pub, bob_priv)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"prime_bits": DEMO_P.bit_length(), "generator": DEMO_G},
        metrics={
            "secrets_match": alice_key == bob_key,
            "derived_key_prefix": alice_key[:16],
            "alice_pub_bits": alice_pub.bit_length(),
            "bob_pub_bits": bob_pub.bit_length(),
        },
        observations=[
            "Alice and Bob derived the exact same SHA-256 session key without sharing private exponents.",
            "Small 61-bit prime keeps the demo instant while illustrating why production requires >=2048-bit DH or X25519.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
