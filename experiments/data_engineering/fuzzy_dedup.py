"""Exact and normalized Levenshtein fuzzy entity deduplication."""

from __future__ import annotations

import re

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-009",
    "title": "Fuzzy Entity Deduplication",
    "category": "data_engineering",
    "problem_statement": (
        "Collapse duplicate entity names containing casing, punctuation, whitespace, "
        "and minor spelling typos into canonical clusters without external libraries."
    ),
    "explanation": (
        "Normalizes strings by lowercasing and stripping non-alphanumeric tokens, then "
        "computes exact matches followed by normalized Levenshtein similarity "
        "1 - edit_distance / max(len(a), len(b)) with greedy cluster assignment."
    ),
    "time_complexity": "O(n^2 * L^2) worst case without blocking keys",
    "space_complexity": "O(n + L) using two-row Levenshtein DP",
    "applications": [
        "Vendor and company master data management (MDM)",
        "CRM contact record merging",
        "Catalog title normalization",
    ],
    "limitations": [
        "Pairwise comparisons scale quadratically without phonetic or prefix blocking.",
        "Greedy first-seen representative choice depends on input order.",
    ],
    "example_input": "10 company name variants with typos and punctuation",
    "example_output": "4 canonical entity clusters at similarity threshold 0.80",
}


def normalize_text(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.strip().lower()).strip()


def levenshtein_distance(a: str, b: str) -> int:
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ch_a in enumerate(a, start=1):
        curr = [i]
        for j, ch_b in enumerate(b, start=1):
            cost = 0 if ch_a == ch_b else 1
            curr.append(min(curr[j - 1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def normalized_similarity(a: str, b: str) -> float:
    na, nb = normalize_text(a), normalize_text(b)
    if not na and not nb:
        return 1.0
    if na == nb:
        return 1.0
    return 1.0 - levenshtein_distance(na, nb) / max(len(na), len(nb))


def deduplicate_entities(records: list[str], threshold: float = 0.80) -> list[list[str]]:
    """Group similar strings into clusters using exact then Levenshtein matching."""
    clusters: list[list[str]] = []
    reps: list[str] = []
    exact_map: dict[str, int] = {}
    for item in records:
        norm = normalize_text(item)
        if norm in exact_map:
            clusters[exact_map[norm]].append(item)
            continue
        matched = None
        for idx, rep in enumerate(reps):
            if normalized_similarity(norm, rep) >= threshold:
                matched = idx
                break
        if matched is None:
            matched = len(clusters)
            clusters.append([item])
            reps.append(norm)
        else:
            clusters[matched].append(item)
        exact_map[norm] = matched
    return clusters


def run_experiment() -> dict:
    names = [
        "Acme Robotics Inc",
        "acme robotics inc.",
        "Acme Robotic Inc",
        "Northstar Analytics",
        "Northstar Analytic",
        "Global Logistics Co",
        "Global  Logistics Co.",
        "Globall Logistics Co",
        "Pixel Forge Labs",
        "Pixel Forge Lab",
    ]
    clusters = deduplicate_entities(names, threshold=0.82)
    return build_result(
        task_id="DE-009",
        title=str(EXPERIMENT_META["title"]),
        parameters={"input_records": len(names), "threshold": 0.82},
        metrics={
            "cluster_count": len(clusters),
            "duplicates_collapsed": len(names) - len(clusters),
            "largest_cluster_size": max(len(c) for c in clusters),
            "cluster_reps": [c[0] for c in clusters],
        },
        observations=[
            f"Merged {len(names)} noisy strings into {len(clusters)} canonical entity clusters.",
            "Exact normalized lookup fast-paths punctuation/casing variants before Levenshtein DP.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
