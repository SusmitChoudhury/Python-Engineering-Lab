"""Extended Euclidean algorithm (Bezout coefficients) and modular inverse."""

from __future__ import annotations

from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-021",
    "title": "Extended Euclid & Mod Inverse",
    "category": "security_cryptography",
    "problem_statement": (
        "Compute gcd(a, b) together with Bezout coefficients (x, y) satisfying "
        "a*x + b*y = gcd(a, b), and derive modular multiplicative inverses a^(-1) mod m."
    ),
    "explanation": (
        "Iterative extended Euclid maintains remainders and Bezout coefficient pairs without "
        "recursion-depth limits. An inverse exists iff gcd(a, m) == 1, in which case "
        "x mod m satisfies (a * x) % m == 1."
    ),
    "time_complexity": "O(log min(a, b))",
    "space_complexity": "O(1) iterative registers",
    "applications": [
        "RSA private exponent derivation (d = e^(-1) mod phi(n))",
        "Shamir Lagrange interpolation over finite fields",
        "Solving linear congruences and CRT reconstruction",
    ],
    "limitations": [
        "Arithmetic utility only; Python's iterative form is not constant-time against side channels.",
        "Throws ValueError when modulus <= 1 or gcd(a, m) != 1.",
    ],
    "example_input": "extended_gcd(240, 46); mod_inverse(17, 3120)",
    "example_output": "(2, -9, 47); 2753",
}


def extended_gcd(a: int, b: int) -> tuple[int, int, int]:
    """Return (g, x, y) such that a*x + b*y == g == gcd(a, b)."""
    old_r, r = a, b
    old_s, s = 1, 0
    old_t, t = 0, 1
    while r != 0:
        q = old_r // r
        old_r, r = r, old_r - q * r
        old_s, s = s, old_s - q * s
        old_t, t = t, old_t - q * t
    if old_r < 0:
        return (-old_r, -old_s, -old_t)
    return (old_r, old_s, old_t)


def mod_inverse(a: int, modulus: int) -> int:
    if modulus <= 1:
        raise ValueError("modulus must be > 1")
    g, x, _ = extended_gcd(a % modulus, modulus)
    if g != 1:
        raise ValueError(f"{a} has no modular inverse modulo {modulus} (gcd={g})")
    return x % modulus


def run_experiment() -> dict[str, Any]:
    g, x, y = extended_gcd(240, 46)
    inv = mod_inverse(17, 3120)
    non_inv_error = False
    try:
        mod_inverse(6, 9)
    except ValueError:
        non_inv_error = True
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"gcd_pair": [240, 46], "inverse_query": [17, 3120]},
        metrics={
            "gcd": g,
            "bezout_x": x,
            "bezout_y": y,
            "bezout_verified": 240 * x + 46 * y == g,
            "mod_inverse_17_3120": inv,
            "inverse_verified": (17 * inv) % 3120 == 1,
            "non_coprime_rejected": non_inv_error,
        },
        observations=[
            "Bezout identity 240*x + 46*y = 2 held exactly without recursion.",
            "mod_inverse(17, 3120) yielded 2753, matching textbook RSA exponent derivation.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
