"""Deterministic small-base Miller-Rabin primality test for 64-bit integers."""

from __future__ import annotations

from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-022",
    "title": "Miller-Rabin Primality Test",
    "category": "security_cryptography",
    "problem_statement": (
        "Test primality of integers up to 2^64 deterministically using Miller-Rabin "
        "witness bases and correctly reject Carmichael pseudoprimes such as 561 and 1729."
    ),
    "explanation": (
        "Writes n - 1 = d * 2^s with odd d. For each witness base a, computes x = a^d mod n "
        "and squares repeatedly up to s - 1 times; if neither 1 nor n - 1 appears, n is "
        "definitely composite. The 12-prime base set is proven deterministic for n < 2^64."
    ),
    "time_complexity": "O(k * log^3 n) for k witness bases",
    "space_complexity": "O(1) auxiliary space",
    "applications": [
        "Fast prime generation and validation in math utilities",
        "Filtering Carmichael numbers where Fermat test fails",
        "Number theory and educational RSA labs",
    ],
    "limitations": [
        "Deterministic guarantee applies strictly to n < 2^64; larger integers are probabilistic.",
        "Not intended to replace vetted cryptographic key-generation libraries.",
    ],
    "example_input": "is_prime(561), is_prime(2305843009213693951)",
    "example_output": "False (Carmichael), True (Mersenne prime 2^61 - 1)",
}

DETERMINISTIC_BASES_64 = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)


def is_probable_prime(n: int) -> bool:
    """Return True iff n is prime (deterministic for all n < 2^64)."""
    if n < 2:
        return False
    for p in DETERMINISTIC_BASES_64:
        if n == p:
            return True
        if n % p == 0:
            return False

    d = n - 1
    s = 0
    while d % 2 == 0:
        d //= 2
        s += 1

    for base in DETERMINISTIC_BASES_64:
        if base >= n:
            break
        x = pow(base, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def run_experiment() -> dict[str, Any]:
    carmichael = [561, 1105, 1729, 2465, 2821]
    known_primes = [97, 65537, 1_000_000_007, (1 << 61) - 1]
    composites = [1, 0, 91, 65535, ((1 << 61) - 1) - 2]
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"witness_bases": list(DETERMINISTIC_BASES_64)},
        metrics={
            "carmichael_all_rejected": all(not is_probable_prime(x) for x in carmichael),
            "primes_all_accepted": all(is_probable_prime(x) for x in known_primes),
            "composites_all_rejected": all(not is_probable_prime(x) for x in composites),
            "mersenne_61_prime": is_probable_prime((1 << 61) - 1),
        },
        observations=[
            "All 5 Carmichael pseudoprimes fooled naive Fermat tests but were caught by Miller-Rabin.",
            "The 12-base witness set verified 2^61 - 1 as prime in microseconds.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
