"""Educational Shamir (t, n) threshold secret sharing over GF(p)."""

from __future__ import annotations

import secrets
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-019",
    "title": "Shamir Secret Sharing (Educational)",
    "category": "security_cryptography",
    "problem_statement": (
        "Split a numeric secret into n shares over a prime field GF(p) such that any t "
        "shares reconstruct the exact secret via Lagrange interpolation while fewer than t "
        "shares reveal no information."
    ),
    "explanation": (
        "Constructs a random degree-(t-1) polynomial f(x) over GF(p) with f(0) = secret and "
        "evaluates (i, f(i)) for i = 1..n. Lagrange interpolation at x = 0 recovers f(0) "
        "uniquely from any t distinct shares using modular multiplicative inverses."
    ),
    "time_complexity": "O(n * t) share generation; O(t^2) reconstruction",
    "space_complexity": "O(n + t) shares and polynomial coefficients",
    "applications": [
        "Threshold key backup and quorum recovery concepts",
        "Distributed custody and master-key unsealing education",
        "Demonstrating information-theoretic privacy",
    ],
    "limitations": [
        "EDUCATIONAL ONLY - NOT for production cryptography; lacks constant-time field arithmetic and verifiable share commitments (Feldman VSS).",
        "Uses a fixed Mersenne prime (2**127 - 1), capping secrets to < 127 bits.",
    ],
    "example_input": "secret=987654321012345, threshold=3, n_shares=5",
    "example_output": "any 3 shares recover exact secret; 2 shares fail to match",
}

PRIME = (1 << 127) - 1  # 2^127 - 1 (Mersenne prime)


def _eval_poly(coeffs: list[int], x: int, mod: int) -> int:
    acc = 0
    for coef in reversed(coeffs):
        acc = (acc * x + coef) % mod
    return acc


def split_secret(secret: int, threshold: int, n_shares: int, *, prime: int = PRIME) -> list[tuple[int, int]]:
    if not (2 <= threshold <= n_shares):
        raise ValueError("Require 2 <= threshold <= n_shares")
    if not (0 <= secret < prime):
        raise ValueError("Secret must be in [0, prime)")
    coeffs = [secret] + [secrets.randbelow(prime) for _ in range(threshold - 1)]
    return [(x, _eval_poly(coeffs, x, prime)) for x in range(1, n_shares + 1)]


def reconstruct_secret(shares: list[tuple[int, int]], *, prime: int = PRIME) -> int:
    if len(shares) < 2:
        raise ValueError("Need at least 2 shares")
    xs = [x for x, _ in shares]
    if len(set(xs)) != len(xs):
        raise ValueError("Share x-coordinates must be distinct")
    secret = 0
    for i, (xi, yi) in enumerate(shares):
        num = 1
        den = 1
        for j, (xj, _) in enumerate(shares):
            if i == j:
                continue
            num = (num * (-xj)) % prime
            den = (den * (xi - xj)) % prime
        lagrange = (num * pow(den, -1, prime)) % prime
        secret = (secret + yi * lagrange) % prime
    return secret


def run_experiment() -> dict[str, Any]:
    secret = 2026122399887766
    shares = split_secret(secret, threshold=3, n_shares=5)
    rec_first = reconstruct_secret(shares[:3])
    rec_last = reconstruct_secret([shares[0], shares[2], shares[4]])
    rec_under = reconstruct_secret(shares[:2])
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"threshold": 3, "n_shares": 5, "prime_bits": 127},
        metrics={
            "subset_123_exact": rec_first == secret,
            "subset_135_exact": rec_last == secret,
            "two_shares_match_secret": rec_under == secret,
            "share_count": len(shares),
        },
        observations=[
            "Both 3-share subsets reconstructed the exact secret over GF(2^127 - 1).",
            "Providing only 2 shares (< threshold=3) produced an unrelated random field element.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
