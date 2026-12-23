"""One-hit-wonder Bloom filter cache admission gate."""

from __future__ import annotations

import hashlib
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-012",
    "title": "Bloom Cache Admission Gate",
    "category": "systems_networking",
    "problem_statement": (
        "Prevent one-hit-wonder keys from polluting a bounded cache by admitting a key only "
        "after it has been observed at least once before in a compact Bloom filter."
    ),
    "explanation": (
        "Inspired by CDN Maglev/Akamai second-hit admission, each miss checks a k-hash "
        "bit-array. Unseen keys are recorded in the filter without entering the cache; "
        "keys already present in the filter are admitted into the main cache."
    ),
    "time_complexity": "O(k) per lookup/admission for k hash probes",
    "space_complexity": "O(m) bits for bit-array length m",
    "applications": [
        "CDN edge caches filtering long-tail single-request URLs",
        "Database buffer pool scan-resistance",
        "Key-value store write-amplification reduction",
    ],
    "limitations": [
        "Bloom false positives occasionally admit a true one-hit-wonder on its first visit.",
        "Standard bitset cannot decrement entries; periodic clearing/rotation is needed.",
    ],
    "example_input": "m_bits=2048, k_hashes=4, 150 one-hit keys + 30 repeated hot keys",
    "example_output": "hot keys admitted on 2nd visit while ~90%+ one-hit keys are blocked",
}


class BloomCacheGate:
    """Compact second-hit Bloom filter admission gate using double hashing."""

    def __init__(self, m_bits: int = 2048, k_hashes: int = 4) -> None:
        if m_bits <= 0 or k_hashes <= 0:
            raise ValueError("m_bits and k_hashes must be positive")
        self.m_bits = m_bits
        self.k_hashes = k_hashes
        self._bits = bytearray((m_bits + 7) // 8)
        self.blocked = 0
        self.admitted = 0

    def _indices(self, key: str) -> list[int]:
        digest = hashlib.sha256(key.encode("utf-8")).digest()
        h1 = int.from_bytes(digest[:8], "big")
        h2 = int.from_bytes(digest[8:16], "big") | 1
        return [(h1 + i * h2) % self.m_bits for i in range(self.k_hashes)]

    def seen(self, key: str) -> bool:
        return all((self._bits[idx >> 3] >> (idx & 7)) & 1 for idx in self._indices(key))

    def should_admit(self, key: str) -> bool:
        idxs = self._indices(key)
        present = all((self._bits[idx >> 3] >> (idx & 7)) & 1 for idx in idxs)
        if present:
            self.admitted += 1
            return True
        for idx in idxs:
            self._bits[idx >> 3] |= 1 << (idx & 7)
        self.blocked += 1
        return False

    def reset(self) -> None:
        self._bits = bytearray((self.m_bits + 7) // 8)


def run_experiment() -> dict[str, Any]:
    gate = BloomCacheGate(m_bits=2048, k_hashes=4)
    one_hit = [f"cold:{i}" for i in range(150)]
    hot = [f"hot:{i}" for i in range(30)]
    one_hit_admitted = sum(1 for k in one_hit if gate.should_admit(k))
    hot_first = sum(1 for k in hot if gate.should_admit(k))
    hot_second = sum(1 for k in hot if gate.should_admit(k))
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"m_bits": 2048, "k_hashes": 4, "one_hit": 150, "hot": 30},
        metrics={
            "one_hit_admitted": one_hit_admitted,
            "one_hit_block_rate": round(1.0 - one_hit_admitted / len(one_hit), 4),
            "hot_admitted_first_visit": hot_first,
            "hot_admitted_second_visit": hot_second,
            "memory_bytes": len(gate._bits),
        },
        observations=[
            "Every hot key was admitted by its second request.",
            "Almost all single-visit cold keys were rejected using only 256 bytes of state.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
