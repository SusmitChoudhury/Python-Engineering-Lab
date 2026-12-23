"""MinHash signature generator and Jaccard set-similarity estimator."""

from __future__ import annotations

import hashlib
import re

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-014",
    "title": "MinHash Jaccard",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Compress token shingle sets into fixed-length MinHash signatures and estimate "
        "exact Jaccard similarity |A & B| / |A | B| without storing raw sets."
    ),
    "explanation": (
        "For each independent linear hash function h_i(x) = (a_i * x + b_i) mod p, the "
        "probability that min(h_i(A)) == min(h_i(B)) equals the exact Jaccard similarity "
        "of A and B. Averaging k=64 or 128 hashes bounds estimation error by O(1/sqrt(k))."
    ),
    "time_complexity": "O(k * |S|) signature build, O(k) comparison",
    "space_complexity": "O(k) integer signature per document",
    "applications": [
        "Web-scale near-duplicate page detection with LSH banding",
        "Fast dataset overlap estimation across large log partitions",
        "Compact plagiarism screening indexes",
    ],
    "limitations": [
        "Probabilistic estimate has variance ~ J*(1-J)/k.",
        "Very short documents produce sparse shingle sets with noisy hashes.",
    ],
    "example_input": "64-hash MinHash signatures on overlapping and disjoint 3-shingle sets",
    "example_output": "Exact vs estimated Jaccard similarity and absolute error",
}

_PRIME = 2_147_483_647  # Mersenne prime 2^31 - 1
_WORD_RE = re.compile(r"[a-z0-9]+")


def word_shingles(text: str, *, k: int = 2) -> set[str]:
    """Build k-word shingles from lowercased text."""
    words = _WORD_RE.findall(text.lower())
    if len(words) < k:
        return {" ".join(words)} if words else set()
    return {" ".join(words[i : i + k]) for i in range(len(words) - k + 1)}


def _shingle_ids(shingles: set[str]) -> list[int]:
    return [int.from_bytes(hashlib.blake2b(s.encode("utf-8"), digest_size=4).digest(), "big") % _PRIME for s in shingles]


def exact_jaccard(set_a: set[str], set_b: set[str]) -> float:
    union = set_a | set_b
    return len(set_a & set_b) / len(union) if union else 1.0


def build_hash_coeffs(num_hashes: int = 64, *, seed: int = 19) -> list[tuple[int, int]]:
    """Generate deterministic (a, b) universal hash parameters."""
    import random

    rng = random.Random(seed)
    return [(rng.randrange(1, _PRIME), rng.randrange(0, _PRIME)) for _ in range(num_hashes)]


def minhash_signature(shingles: set[str], coeffs: list[tuple[int, int]]) -> list[int]:
    """Compute MinHash signature vector for a shingle set."""
    ids = _shingle_ids(shingles)
    if not ids:
        return [_PRIME] * len(coeffs)
    return [min((a * x + b) % _PRIME for x in ids) for a, b in coeffs]


def estimate_jaccard(sig_a: list[int], sig_b: list[int]) -> float:
    matches = sum(1 for x, y in zip(sig_a, sig_b, strict=True) if x == y)
    return matches / len(sig_a)


def run_experiment() -> dict:
    s1 = word_shingles("the quick brown fox jumps over the lazy dog near the river bank", k=2)
    s2 = word_shingles("the quick brown fox leaps over the lazy dog near the river bank", k=2)
    s3 = word_shingles("sql databases store relational tables inside fixed disk buffer pages", k=2)
    coeffs = build_hash_coeffs(num_hashes=128, seed=19)
    sig1, sig2, sig3 = (minhash_signature(s, coeffs) for s in (s1, s2, s3))
    exact_12 = exact_jaccard(s1, s2)
    est_12 = estimate_jaccard(sig1, sig2)
    exact_13 = exact_jaccard(s1, s3)
    est_13 = estimate_jaccard(sig1, sig3)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"num_hashes": 128, "shingle_k": 2},
        metrics={
            "exact_similar": round(exact_12, 4),
            "estimated_similar": round(est_12, 4),
            "abs_error_similar": round(abs(exact_12 - est_12), 4),
            "exact_disjoint": round(exact_13, 4),
            "estimated_disjoint": round(est_13, 4),
        },
        observations=[
            f"Similar pair exact J={exact_12:.3f} vs MinHash est={est_12:.3f} (error={abs(exact_12 - est_12):.3f}).",
            f"Disjoint pair yielded exact={exact_13:.3f}, estimated={est_13:.3f}.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
