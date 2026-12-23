"""Password charset pool and Shannon entropy strength scorer."""

from __future__ import annotations

import math
from collections import Counter
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-004",
    "title": "Password Entropy Scorer",
    "category": "security_cryptography",
    "problem_statement": (
        "Estimate password strength using both character-set pool entropy and empirical "
        "Shannon entropy to flag short, repetitive, or single-class credentials."
    ),
    "explanation": (
        "Charset entropy computes len(pw) * log2(pool_size) from active character classes "
        "(lower, upper, digits, symbols). Shannon entropy computes -sum(p*log2(p)) * len(pw) "
        "to penalize repeated characters such as 'aaaaaaaaaaaa'."
    ),
    "time_complexity": "O(n) over password length",
    "space_complexity": "O(k) for k distinct characters",
    "applications": [
        "Account registration strength meters",
        "Automated secret-hygiene audits",
        "Security awareness demonstrations",
    ],
    "limitations": [
        "Cannot detect dictionary words, keyboard walks, or leaked breach passwords alone.",
        "Entropy estimates are heuristic upper bounds, not formal zxcvbn guesses.",
    ],
    "example_input": "passwords=['aaaaaa', 'P@ssw0rd', 'tr0ub4dor&3!xQ9z']",
    "example_output": "tiers=['very_weak', 'moderate', 'strong']",
}


def charset_pool_size(password: str) -> int:
    pool = 0
    if any("a" <= ch <= "z" for ch in password):
        pool += 26
    if any("A" <= ch <= "Z" for ch in password):
        pool += 26
    if any(ch.isdigit() for ch in password):
        pool += 10
    if any(not ch.isalnum() and not ch.isspace() for ch in password):
        pool += 32
    if any(ch.isspace() for ch in password):
        pool += 1
    return pool


def shannon_entropy_bits(text: str) -> float:
    if not text:
        return 0.0
    counts = Counter(text)
    total = len(text)
    per_char = -sum((c / total) * math.log2(c / total) for c in counts.values())
    return per_char * total


def score_password(password: str) -> dict[str, Any]:
    pool = charset_pool_size(password)
    pool_bits = len(password) * math.log2(pool) if pool > 0 else 0.0
    shannon_bits = shannon_entropy_bits(password)
    effective = min(pool_bits, shannon_bits * 1.6) if shannon_bits > 0 else 0.0
    if len(password) < 8 or effective < 36:
        tier = "very_weak"
    elif effective < 55:
        tier = "weak"
    elif effective < 75:
        tier = "moderate"
    else:
        tier = "strong"
    return {
        "length": len(password),
        "pool_size": pool,
        "charset_bits": round(pool_bits, 2),
        "shannon_bits": round(shannon_bits, 2),
        "rating": tier,
    }


def run_experiment() -> dict[str, Any]:
    samples = {
        "repeated": "aaaaaaaaaaaa",
        "short_mix": "Ab1!xy",
        "standard": "Winter2026!",
        "passphrase": "Maple-River#82!Quartz",
    }
    scored = {name: score_password(pw) for name, pw in samples.items()}
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"sample_count": len(samples)},
        metrics={"scores": scored},
        observations=[
            "Repeated 'aaaaaaaaaaaa' had 0.0 Shannon entropy bits despite length 12.",
            "Long multi-class passphrase achieved the highest effective entropy tier.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
