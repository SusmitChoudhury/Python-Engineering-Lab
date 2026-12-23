"""Run-length encoding (RLE) and delta-encoding integer compression codecs."""

from __future__ import annotations

import itertools

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-017",
    "title": "RLE & Delta Codec",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Compress repetitive sequences via run-length (value, count) pairs and smooth "
        "sorted or slowly drifting integer series via delta encoding plus lossless decode."
    ),
    "explanation": (
        "Columnar stores exploit data shape: repeated categorical flags collapse tightly "
        "under RLE, while timestamps and auto-increment IDs reduce to tiny deltas that "
        "compress far better downstream than raw 64-bit values."
    ),
    "time_complexity": "O(N) encode and decode",
    "space_complexity": "O(N) worst-case output",
    "applications": [
        "Parquet/ORC columnar storage encodings",
        "Time-series timestamp delta compression",
        "Bitmap and sparse-flag telemetry serialization",
    ],
    "limitations": [
        "High-entropy alternating data expands 2x under naive RLE.",
        "Delta encoding requires prefix sums for random element access.",
    ],
    "example_input": "Repeated status flags and monotonic microsecond timestamps",
    "example_output": "Encoded sizes, max delta vs max raw, and exact round-trip verification",
}


def rle_encode[T](items: list[T]) -> list[tuple[T, int]]:
    """Run-length encode a sequence into (value, run_length) tuples."""
    if not items:
        return []
    runs: list[tuple[T, int]] = []
    cur = items[0]
    count = 1
    for item in items[1:]:
        if item == cur:
            count += 1
        else:
            runs.append((cur, count))
            cur = item
            count = 1
    runs.append((cur, count))
    return runs


def rle_decode[T](runs: list[tuple[T, int]]) -> list[T]:
    """Expand (value, run_length) pairs back into the original sequence."""
    out: list[T] = []
    for val, count in runs:
        out.extend([val] * count)
    return out


def delta_encode(values: list[int]) -> list[int]:
    """Encode integer sequence as [v0, v1-v0, v2-v1, ...]."""
    if not values:
        return []
    return [values[0], *(b - a for a, b in itertools.pairwise(values))]


def delta_decode(deltas: list[int]) -> list[int]:
    """Reconstruct integer sequence from prefix differences."""
    if not deltas:
        return []
    out = [deltas[0]]
    for d in deltas[1:]:
        out.append(out[-1] + d)
    return out


def run_experiment() -> dict:
    flags = ["OK"] * 40 + ["WARN"] * 5 + ["OK"] * 55
    runs = rle_encode(flags)
    timestamps = [1_700_000_000 + i * 10 + (i % 3) for i in range(50)]
    deltas = delta_encode(timestamps)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"flag_len": len(flags), "ts_len": len(timestamps)},
        metrics={
            "rle_pairs": len(runs),
            "rle_lossless": rle_decode(runs) == flags,
            "delta_lossless": delta_decode(deltas) == timestamps,
            "max_step_delta": max(deltas[1:]),
            "max_raw_value": max(timestamps),
        },
        observations=[
            f"RLE compressed {len(flags)} status entries into {len(runs)} (value, count) pairs.",
            f"Delta encoding shrank timestamps up to {max(timestamps)} down to max step {max(deltas[1:])}.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
