"""Bloom Filter probabilistic set using double hashing over a compact bytearray."""

from __future__ import annotations

import hashlib
import math

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DS-016",
    "title": "Bloom Filter Probabilistic Set",
    "category": "data_structures",
    "problem_statement": (
        "Answer membership queries over huge key sets in sub-linear bit space when zero false "
        "negatives are mandatory and a small tunable false-positive rate is acceptable."
    ),
    "explanation": (
        "Bit-array size m and hash count k are derived from target capacity n and false-positive "
        "rate p via m = -n ln(p) / (ln 2)^2 and k = (m / n) ln 2. Kirsch-Mitzenmacher double "
        "hashing derives k bit indices from two independent 64-bit SHA-256 slices."
    ),
    "time_complexity": "add O(k), contains O(k) where k is typically 5 to 10",
    "space_complexity": "O(m) bits, roughly 9.6 bits/item at 1% false-positive rate",
    "applications": [
        "LSM-tree SSTable negative-lookup pre-filtering",
        "Web crawler seen-URL deduplication",
        "Cache penetration guards against unknown keys",
    ],
    "limitations": [
        "False positives occur with tuned probability p once items are inserted.",
        "Standard Bloom filters do not support deletion (clearing bits causes false negatives).",
    ],
    "example_input": "capacity=500, fp_rate=0.01; add 500 keys; probe 1000 unseen keys",
    "example_output": "false_negatives=0, observed_fp_rate~0.01",
}


class BloomFilter:
    """Space-efficient probabilistic set with zero false negatives."""

    def __init__(self, expected_items: int, fp_rate: float = 0.01) -> None:
        if expected_items <= 0:
            raise ValueError("expected_items must be positive")
        if not 0.0 < fp_rate < 1.0:
            raise ValueError("fp_rate must lie strictly between 0 and 1")
        ln2 = math.log(2.0)
        self.bit_count = max(8, math.ceil(-expected_items * math.log(fp_rate) / (ln2 * ln2)))
        self.hash_count = max(1, round((self.bit_count / expected_items) * ln2))
        self._bits = bytearray((self.bit_count + 7) // 8)
        self._items_added = 0

    def _indices(self, item: str) -> list[int]:
        digest = hashlib.sha256(item.encode("utf-8")).digest()
        h1 = int.from_bytes(digest[:8], "big")
        h2 = int.from_bytes(digest[8:16], "big") or 1
        return [(h1 + i * h2) % self.bit_count for i in range(self.hash_count)]

    def add(self, item: str) -> None:
        for idx in self._indices(item):
            self._bits[idx >> 3] |= 1 << (idx & 7)
        self._items_added += 1

    def __contains__(self, item: str) -> bool:
        return all((self._bits[idx >> 3] >> (idx & 7)) & 1 for idx in self._indices(item))

    @property
    def byte_size(self) -> int:
        return len(self._bits)

    @property
    def fill_ratio(self) -> float:
        set_bits = sum(b.bit_count() for b in self._bits)
        return set_bits / self.bit_count


def run_experiment() -> dict:
    bf = BloomFilter(expected_items=500, fp_rate=0.01)
    present = [f"item:{i}" for i in range(500)]
    for item in present:
        bf.add(item)
    false_negatives = sum(1 for item in present if item not in bf)
    absent = [f"miss:{i}" for i in range(1000)]
    false_positives = sum(1 for item in absent if item in bf)
    return build_result(
        task_id="DS-016",
        title=str(EXPERIMENT_META["title"]),
        parameters={"expected_items": 500, "target_fp_rate": 0.01},
        metrics={
            "bit_count": bf.bit_count,
            "byte_size": bf.byte_size,
            "hash_count": bf.hash_count,
            "fill_ratio": round(bf.fill_ratio, 4),
            "false_negatives": false_negatives,
            "observed_fp_rate": round(false_positives / len(absent), 4),
        },
        observations=[
            "Zero false negatives occurred across all 500 inserted members.",
            "Observed false-positive rate tracked the analytical target using ~600 bytes total.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
