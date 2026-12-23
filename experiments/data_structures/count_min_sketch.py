"""Count-Min Sketch for sub-linear approximate frequency estimation in streams."""

from __future__ import annotations

import hashlib
import math

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DS-030",
    "title": "Count-Min Sketch Frequency Estimator",
    "category": "data_structures",
    "problem_statement": (
        "Estimate item frequencies over unbounded streams using fixed sub-linear memory when "
        "small one-sided overestimation error is acceptable."
    ),
    "explanation": (
        "A depth x width counter matrix hashes each key into one bucket per row using "
        "independent hashes. Updates increment all d buckets; queries return the minimum across "
        "rows so estimates never undercount true frequencies for non-negative updates."
    ),
    "time_complexity": "update O(d), estimate O(d)",
    "space_complexity": "O(d * w) counters where w=ceil(e/eps), d=ceil(ln(1/delta))",
    "applications": [
        "Heavy-hitter detection in network packet telemetry",
        "Approximate query-frequency tracking in databases",
        "Cache admission frequency filters (e.g., TinyLFU)",
    ],
    "limitations": [
        "Hash collisions cause one-sided overestimation; never underestimates positive streams.",
        "Standard sketch cannot enumerate keys without a companion heap.",
    ],
    "example_input": "eps=0.01, delta=0.01; stream with 'hot' repeated 500x",
    "example_output": "estimate('hot') >= 500 and close to 500",
}


class CountMinSketch:
    """Deterministic-hash Count-Min Sketch with configurable error bounds."""

    def __init__(self, width: int = 272, depth: int = 5) -> None:
        if width <= 0 or depth <= 0:
            raise ValueError("width and depth must be positive")
        self.width = width
        self.depth = depth
        self._table = [[0] * width for _ in range(depth)]
        self.total_count = 0

    @classmethod
    def from_error_bounds(cls, epsilon: float = 0.01, delta: float = 0.01) -> CountMinSketch:
        if not (0.0 < epsilon < 1.0 and 0.0 < delta < 1.0):
            raise ValueError("epsilon and delta must lie in (0, 1)")
        width = math.ceil(math.e / epsilon)
        depth = math.ceil(math.log(1.0 / delta))
        return cls(width=width, depth=depth)

    def _bucket(self, row: int, key: str) -> int:
        payload = f"{row}:{key}".encode()
        digest = hashlib.blake2b(payload, digest_size=8).digest()
        return int.from_bytes(digest, "big") % self.width

    def add(self, key: str, count: int = 1) -> None:
        if count < 0:
            raise ValueError("standard Count-Min Sketch requires non-negative counts")
        for r in range(self.depth):
            self._table[r][self._bucket(r, key)] += count
        self.total_count += count

    def estimate(self, key: str) -> int:
        return min(self._table[r][self._bucket(r, key)] for r in range(self.depth))

    def merge(self, other: CountMinSketch) -> CountMinSketch:
        if self.width != other.width or self.depth != other.depth:
            raise ValueError("sketches must share identical dimensions to merge")
        merged = CountMinSketch(self.width, self.depth)
        for r in range(self.depth):
            merged._table[r] = [a + b for a, b in zip(self._table[r], other._table[r], strict=True)]
        merged.total_count = self.total_count + other.total_count
        return merged


def run_experiment() -> dict:
    cms = CountMinSketch.from_error_bounds(epsilon=0.01, delta=0.01)
    cms.add("hot", 500)
    for i in range(400):
        cms.add(f"tail:{i}", 1)
    est_hot = cms.estimate("hot")
    est_tail = cms.estimate("tail:42")
    return build_result(
        task_id="DS-030",
        title=str(EXPERIMENT_META["title"]),
        parameters={"width": cms.width, "depth": cms.depth, "total_events": cms.total_count},
        metrics={
            "true_hot": 500,
            "estimated_hot": est_hot,
            "hot_overestimate": est_hot - 500,
            "estimated_tail_42": est_tail,
        },
        observations=[
            "Taking the row-wise minimum suppressed hash-collision noise.",
            "Estimate remained strictly >= exact count while storing fixed 2D counters.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
