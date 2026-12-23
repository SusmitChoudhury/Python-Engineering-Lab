"""Deterministic SHA-256 composite surrogate key generator."""

from __future__ import annotations

import hashlib
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-027",
    "title": "Deterministic SHA-256 Surrogate Keys",
    "category": "data_engineering",
    "problem_statement": (
        "Generate collision-resistant, order-independent surrogate keys from multi-column "
        "natural keys without relying on centralized auto-increment sequences."
    ),
    "explanation": (
        "Serializes each business key component with an explicit null sentinel and "
        "length-prefixed encoding (avoiding delimiter ambiguity such as ('a|b','c') vs "
        "('a','b|c')), then digests the canonical UTF-8 byte sequence via SHA-256."
    ),
    "time_complexity": "O(n * k * L) for n rows with k key parts",
    "space_complexity": "O(n) generated key list",
    "applications": [
        "Data Vault hash keys and multi-region lakehouse ingestion",
        "Parallel ETL pipelines without sequence lock contention",
        "Cross-system entity join keys with null safety",
    ],
    "limitations": [
        "Truncated hashes carry tiny birthday-paradox collision risk at extreme scale.",
        "Wide hex strings occupy more index storage than 64-bit integer sequences.",
    ],
    "example_input": "Composite natural keys including nulls and embedded delimiters",
    "example_output": "Collision-free canonical SHA-256 surrogate keys",
}


def make_surrogate_key(*parts: Any, hex_len: int = 32) -> str:
    """Build a canonical length-prefixed SHA-256 surrogate key."""
    encoded_parts: list[str] = []
    for part in parts:
        if part is None:
            encoded_parts.append("N:")
        else:
            text = str(part).strip().lower()
            encoded_parts.append(f"V{len(text)}:{text}")
    payload = "|".join(encoded_parts).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:hex_len]


def generate_keys(
    records: list[dict[str, Any]],
    key_cols: list[str],
    hex_len: int = 32,
) -> list[str]:
    return [make_surrogate_key(*(rec.get(c) for c in key_cols), hex_len=hex_len) for rec in records]


def run_experiment() -> dict:
    records = [
        {"tenant": "a|b", "code": "c"},
        {"tenant": "a", "code": "b|c"},
        {"tenant": "acme", "code": None},
        {"tenant": "ACME", "code": "x1"},
        {"tenant": "acme", "code": " x1 "},
        {"tenant": None, "code": "x1"},
    ]
    keys = generate_keys(records, ["tenant", "code"])
    return build_result(
        task_id="DE-027",
        title=str(EXPERIMENT_META["title"]),
        parameters={"records": len(records), "hex_len": 32},
        metrics={
            "generated_count": len(keys),
            "unique_keys": len(set(keys)),
            "delimiter_collision_avoided": keys[0] != keys[1],
            "case_trim_invariant": keys[3] == keys[4],
        },
        observations=[
            "Length-prefixed encoding kept ('a|b','c') and ('a','b|c') cryptographically distinct.",
            "Normalized casing/whitespace merged ('ACME','x1') and ('acme',' x1 ') onto one key.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
