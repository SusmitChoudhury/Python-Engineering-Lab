"""64-bit SimHash locality-sensitive fingerprint and Hamming near-duplicate detector."""

from __future__ import annotations

import hashlib
import re
from collections import Counter

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-015",
    "title": "SimHash Fingerprint",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Compress arbitrary text documents into 64-bit locality-sensitive SimHash integers "
        "so near-duplicates differ by only a small Hamming bit distance."
    ),
    "explanation": (
        "Each weighted token hash votes +weight for 1-bits and -weight for 0-bits across "
        "64 accumulator lanes. Thresholding positive lanes to 1 yields a compact fingerprint "
        "whose Hamming distance (popcount of XOR) mirrors document dissimilarity."
    ),
    "time_complexity": "O(64 * |unique tokens|) per document",
    "space_complexity": "O(1) 64-bit output per document",
    "applications": [
        "Crawl deduplication in web search engines",
        "Grouping near-identical log lines at high ingestion rates",
        "Memory-efficient 8-byte document signatures",
    ],
    "limitations": [
        "Single-word edits on very short strings flip more bits than on long articles.",
        "Cryptographic hashes destroy similarity; SimHash is for LSH, not integrity.",
    ],
    "example_input": "Original doc, 1-word edited variant, and unrelated doc",
    "example_output": "64-bit hex fingerprints and pairwise Hamming distances",
}

_WORD_RE = re.compile(r"[a-z0-9]+")


def simhash64(text: str) -> int:
    """Compute 64-bit weighted SimHash fingerprint for text."""
    counts = Counter(_WORD_RE.findall(text.lower()))
    acc = [0] * 64
    for token, weight in counts.items():
        digest = int.from_bytes(hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest(), "big")
        for bit in range(64):
            if (digest >> bit) & 1:
                acc[bit] += weight
            else:
                acc[bit] -= weight
    fingerprint = 0
    for bit, total in enumerate(acc):
        if total > 0:
            fingerprint |= 1 << bit
    return fingerprint


def hamming_distance(a: int, b: int) -> int:
    """Return exact count of differing bits between two integer fingerprints."""
    return (a ^ b).bit_count()


def run_experiment() -> dict:
    base = (
        "distributed storage systems replicate write ahead logs across multiple nodes "
        "to preserve durability and fast recovery after unexpected hardware faults"
    )
    near = (
        "distributed storage systems replicate write ahead logs across multiple nodes "
        "to preserve durability and quick recovery after unexpected hardware faults"
    )
    unrelated = "banana smoothie recipe blends frozen berries yogurt honey and fresh mint leaves"
    fp_base = simhash64(base)
    fp_near = simhash64(near)
    fp_diff = simhash64(unrelated)
    d_near = hamming_distance(fp_base, fp_near)
    d_diff = hamming_distance(fp_base, fp_diff)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"bits": 64},
        metrics={
            "base_hex": f"{fp_base:016x}",
            "near_hamming": d_near,
            "unrelated_hamming": d_diff,
            "near_closer_than_unrelated": d_near < d_diff,
        },
        observations=[
            f"One-word edit yielded Hamming distance {d_near}/64 bits.",
            f"Unrelated document separated cleanly at {d_diff}/64 bits (near random ~32).",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
