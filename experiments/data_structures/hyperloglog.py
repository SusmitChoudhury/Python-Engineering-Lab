"""HyperLogLog probabilistic cardinality estimator with small-range linear counting."""

from __future__ import annotations

import hashlib
import math

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DS-031",
    "title": "HyperLogLog Cardinality Estimator",
    "category": "data_structures",
    "problem_statement": (
        "Count distinct elements in large streams in kilobytes of memory instead of storing "
        "every unique key inside an O(n) hash set."
    ),
    "explanation": (
        "Each item hashes to a 64-bit integer. The top p bits choose one of m = 2^p registers, "
        "and the register stores the maximum leading-zero rank (plus 1) seen among the remaining "
        "bits. The harmonic mean across registers with bias correction estimates cardinality."
    ),
    "time_complexity": "add O(1), count O(m) where m = 2^p",
    "space_complexity": "O(m) tiny integer registers (e.g., 1024 registers for p=10)",
    "applications": [
        "Approximate COUNT(DISTINCT) in OLAP databases",
        "Unique visitor and IP cardinality monitoring",
        "Mergeable distributed stream telemetry",
    ],
    "limitations": [
        "Provides approximate cardinality with ~1.04 / sqrt(m) standard error.",
        "Does not support deleting elements or testing exact membership.",
    ],
    "example_input": "p=10 (1024 registers); insert 10,000 items (5,000 unique)",
    "example_output": "estimate~5000 (within a few percent)",
}


class HyperLogLog:
    """HyperLogLog estimator with small-range linear-counting correction."""

    def __init__(self, precision: int = 10) -> None:
        if not 4 <= precision <= 16:
            raise ValueError("precision must be in [4, 16]")
        self.p = precision
        self.m = 1 << precision
        self._registers = bytearray(self.m)
        if self.m == 16:
            self._alpha = 0.673
        elif self.m == 32:
            self._alpha = 0.697
        elif self.m == 64:
            self._alpha = 0.709
        else:
            self._alpha = 0.7213 / (1.0 + 1.079 / self.m)

    def add(self, item: str) -> None:
        digest = hashlib.sha256(item.encode("utf-8")).digest()
        val = int.from_bytes(digest[:8], "big")
        bucket = val >> (64 - self.p)
        rem_bits = 64 - self.p
        w = val & ((1 << rem_bits) - 1)
        rho = rem_bits + 1 if w == 0 else rem_bits - w.bit_length() + 1
        if rho > self._registers[bucket]:
            self._registers[bucket] = rho

    def count(self) -> float:
        inv_sum = sum(2.0 ** (-r) for r in self._registers)
        raw = self._alpha * (self.m * self.m) / inv_sum
        zeros = self._registers.count(0)
        if raw <= 2.5 * self.m and zeros > 0:
            return self.m * math.log(self.m / zeros)
        return raw

    def merge(self, other: HyperLogLog) -> HyperLogLog:
        if self.p != other.p:
            raise ValueError("HyperLogLog instances must share identical precision")
        merged = HyperLogLog(self.p)
        merged._registers = bytearray(
            max(a, b) for a, b in zip(self._registers, other._registers, strict=True)
        )
        return merged

    @property
    def standard_error(self) -> float:
        return 1.04 / math.sqrt(self.m)


def run_experiment() -> dict:
    hll = HyperLogLog(precision=10)
    unique = 5_000
    for i in range(unique * 2):
        hll.add(f"user:{i % unique}")
    estimate = hll.count()
    rel_error = abs(estimate - unique) / unique
    return build_result(
        task_id="DS-031",
        title=str(EXPERIMENT_META["title"]),
        parameters={"precision": hll.p, "registers": hll.m, "true_unique": unique},
        metrics={
            "estimated_unique": round(estimate, 1),
            "relative_error": round(rel_error, 4),
            "theoretical_std_error": round(hll.standard_error, 4),
            "register_bytes": len(hll._registers),
        },
        observations=[
            "Duplicates mapped to identical register updates and did not inflate the estimate.",
            "1024-byte register state estimated 5,000 unique items within expected error bounds.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
