"""Educational tiny-prime textbook RSA keygen, encrypt, decrypt, and sign demo."""

from __future__ import annotations

import math
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-023",
    "title": "Toy RSA Roundtrip (Educational)",
    "category": "security_cryptography",
    "problem_statement": (
        "Illustrate RSA key generation, public-key encryption, private-key decryption, "
        "and modular signature verification using tiny textbook primes."
    ),
    "explanation": (
        "Given distinct primes p and q, computes modulus n = p * q and totient phi = (p-1)*(q-1), "
        "picks public exponent e coprime to phi, and computes d = pow(e, -1, phi). "
        "Encryption evaluates m^e mod n and decryption recovers m = c^d mod n."
    ),
    "time_complexity": "O(log^3 n) modular exponentiations",
    "space_complexity": "O(log n) key and message integers",
    "applications": [
        "Classroom demonstrations of trapdoor one-way functions",
        "Verifying Euler's theorem m^(ed) === m (mod n)",
        "Explaining why OAEP/PSS padding is essential in real systems",
    ],
    "limitations": [
        "EDUCATIONAL ONLY - NOT for production cryptography; tiny primes are trivially factored and unpadded textbook RSA is malleable and deterministic.",
        "Messages must be strictly integers 0 <= m < n.",
    ],
    "example_input": "p=1009, q=1013, e=65537, message=424242",
    "example_output": "decrypt(encrypt(424242)) == 424242",
}


def generate_toy_rsa(p: int, q: int, e: int = 65537) -> tuple[tuple[int, int], tuple[int, int]]:
    """Return ((e, n), (d, n)) for distinct toy primes p and q."""
    if p == q or p < 3 or q < 3:
        raise ValueError("Require distinct odd primes p and q")
    n = p * q
    phi = (p - 1) * (q - 1)
    if math.gcd(e, phi) != 1:
        raise ValueError(f"e={e} is not coprime to phi(n)={phi}")
    d = pow(e, -1, phi)
    return ((e, n), (d, n))


def rsa_apply(value: int, key: tuple[int, int]) -> int:
    exp, n = key
    if not (0 <= value < n):
        raise ValueError("Message integer must satisfy 0 <= value < n")
    return pow(value, exp, n)


def run_experiment() -> dict[str, Any]:
    pub, priv = generate_toy_rsa(1009, 1013, e=17)
    msg = 424242
    cipher = rsa_apply(msg, pub)
    plain = rsa_apply(cipher, priv)
    sig = rsa_apply(12345, priv)
    verified = rsa_apply(sig, pub) == 12345
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"p": 1009, "q": 1013, "e": 17, "modulus_n": pub[1]},
        metrics={
            "ciphertext": cipher,
            "decrypted": plain,
            "roundtrip_exact": plain == msg,
            "toy_signature_verified": verified,
        },
        observations=[
            "Textbook modular exponentiation roundtripped m=424242 cleanly under n=1022117.",
            "Signing and verifying reversed the exponent pair (priv then pub) identically.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
