"""Fast hashed Bloom blocklist screening for compromised passwords or bad IPs."""

from __future__ import annotations

import hashlib
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-024",
    "title": "Hashed Blocklist Bloom Filter",
    "category": "security_cryptography",
    "problem_statement": (
        "Screen tokens, domains, or IPs against a large blocklist in constant memory and "
        "time using a salted double-hashed Bloom filter with zero false negatives."
    ),
    "explanation": (
        "Items are salted and hashed with SHA-256 into k independent bit indices via Kirsch-"
        "Mitzenmacher double hashing (h1 + i*h2) mod m. Any missing bit proves non-membership "
        "with certainty; hits trigger an exact fallback lookup when needed."
    ),
    "time_complexity": "O(k) add and check per item",
    "space_complexity": "O(m) bits",
    "applications": [
        "Fast pre-screening against breached credential corpora",
        "Malicious domain/IP edge gateway filtering",
        "Certificate revocation (CRLite-style) compact filters",
    ],
    "limitations": [
        "Probabilistic false positives require secondary exact confirmation on hits.",
        "Unsuitable for dynamic deletions without rebuilding or using counting filters.",
    ],
    "example_input": "50 blocked indicators, probe 50 blocked + 200 clean items",
    "example_output": "zero false negatives and low false-positive rate",
}


class BlocklistBloom:
    """Compact SHA-256 double-hashed Bloom filter for fast blocklist screening."""

    def __init__(self, m_bits: int = 4096, k_hashes: int = 5, *, salt: bytes = b"blocklist-v1") -> None:
        if m_bits <= 0 or k_hashes <= 0:
            raise ValueError("m_bits and k_hashes must be positive")
        self.m_bits = m_bits
        self.k_hashes = k_hashes
        self._salt = salt
        self._bits = bytearray((m_bits + 7) // 8)

    def _indices(self, item: str) -> list[int]:
        digest = hashlib.sha256(self._salt + item.strip().lower().encode("utf-8")).digest()
        h1 = int.from_bytes(digest[:8], "big")
        h2 = int.from_bytes(digest[8:16], "big") | 1
        return [(h1 + i * h2) % self.m_bits for i in range(self.k_hashes)]

    def add(self, item: str) -> None:
        for idx in self._indices(item):
            self._bits[idx >> 3] |= 1 << (idx & 7)

    def might_be_blocked(self, item: str) -> bool:
        return all((self._bits[idx >> 3] >> (idx & 7)) & 1 for idx in self._indices(item))


def run_experiment() -> dict[str, Any]:
    bf = BlocklistBloom(m_bits=4096, k_hashes=5)
    blocked = [f"bad-{i}.example" for i in range(60)]
    for host in blocked:
        bf.add(host)
    clean = [f"ok-{i}.example" for i in range(200)]
    false_negatives = sum(1 for h in blocked if not bf.might_be_blocked(h))
    false_positives = sum(1 for h in clean if bf.might_be_blocked(h))
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"m_bits": 4096, "k_hashes": 5, "blocked_count": len(blocked), "clean_count": len(clean)},
        metrics={
            "false_negatives": false_negatives,
            "false_positives": false_positives,
            "false_positive_rate": round(false_positives / len(clean), 4),
            "memory_bytes": len(bf._bits),
        },
        observations=[
            "Every known blocked domain matched with zero false negatives.",
            "512-byte bitset screened 200 clean domains with minimal false positives.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
