"""Bag-of-words cosine similarity duplicate document detector."""

from __future__ import annotations

import math
import re
from collections import Counter
from itertools import combinations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-013",
    "title": "Cosine Dedup",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Detect duplicate or near-duplicate documents in a corpus by computing pairwise "
        "bag-of-words cosine similarity above a configurable threshold."
    ),
    "explanation": (
        "Representing each document as a normalized term-count vector makes similarity "
        "length-invariant: cosine(A, B) = dot(A, B) / (||A|| * ||B||). Pairs exceeding "
        "the threshold (e.g. 0.8) are flagged as duplicates."
    ),
    "time_complexity": "O(N^2 * V) worst-case pairwise sparse dot products",
    "space_complexity": "O(N * V) sparse Counter vectors",
    "applications": [
        "Removing syndicated news or copied support tickets",
        "Cleaning training corpora before ML indexing",
        "Finding near-identical error stack descriptions",
    ],
    "limitations": [
        "Quadratic pairwise comparison does not scale directly to millions of docs.",
        "Ignores word order so anagrams produce cosine=1.0.",
    ],
    "example_input": "5 documents containing 2 near-duplicate pairs at threshold=0.75",
    "example_output": "Flagged duplicate pairs with exact cosine scores",
}

_WORD_RE = re.compile(r"[a-z0-9]+")


def cosine_similarity(vec_a: Counter[str], vec_b: Counter[str]) -> float:
    """Compute exact cosine similarity between two sparse frequency Counters."""
    if not vec_a or not vec_b:
        return 0.0
    if len(vec_a) > len(vec_b):
        vec_a, vec_b = vec_b, vec_a
    dot = sum(val * vec_b[term] for term, val in vec_a.items() if term in vec_b)
    norm_a = math.sqrt(sum(v * v for v in vec_a.values()))
    norm_b = math.sqrt(sum(v * v for v in vec_b.values()))
    return dot / (norm_a * norm_b)


def find_duplicates(
    documents: dict[str, str],
    *,
    threshold: float = 0.75,
) -> list[tuple[str, str, float]]:
    """Return sorted (doc_a, doc_b, cosine) pairs with similarity >= threshold."""
    vectors = {doc_id: Counter(_WORD_RE.findall(text.lower())) for doc_id, text in documents.items()}
    flagged: list[tuple[str, str, float]] = []
    for id_a, id_b in combinations(sorted(vectors), 2):
        sim = cosine_similarity(vectors[id_a], vectors[id_b])
        if sim >= threshold:
            flagged.append((id_a, id_b, round(sim, 4)))
    flagged.sort(key=lambda item: (-item[2], item[0], item[1]))
    return flagged


def run_experiment() -> dict:
    docs = {
        "d1": "Python async coroutines simplify concurrent network IO tasks cleanly.",
        "d2": "Python async coroutines simplify concurrent network IO tasks easily.",
        "d3": "B-plus tree indexes link leaf pages for fast database range scans.",
        "d4": "Hash join builds an in-memory table on the smaller relation.",
        "d5": "B-plus tree indexes link leaf pages for rapid database range scans.",
    }
    dups = find_duplicates(docs, threshold=0.75)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"documents": len(docs), "threshold": 0.75},
        metrics={
            "duplicate_pairs_found": len(dups),
            "pairs": [{"a": a, "b": b, "cosine": s} for a, b, s in dups],
        },
        observations=[
            f"Detected {len(dups)} near-duplicate pairs cleanly above threshold 0.75.",
            "Cosine normalization kept unrelated database-topic docs well below the cutoff.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
