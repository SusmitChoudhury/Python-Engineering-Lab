"""Greedy pairwise (2-way) combinatorial test suite generator."""

from __future__ import annotations

from itertools import combinations, product

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-006",
    "title": "Pairwise Testing",
    "category": "testing_quality",
    "problem_statement": (
        "Construct a compact set of test configurations that covers every pair of parameter "
        "values at least once instead of enumerating the full Cartesian product."
    ),
    "explanation": (
        "Empirical defect studies show most configuration bugs stem from interactions "
        "between at most two factors. A greedy set-cover algorithm iteratively picks the "
        "row covering the largest number of uncovered value pairs."
    ),
    "time_complexity": "O(P^2 * V^2 * R) greedy selection",
    "space_complexity": "O(P^2 * V^2) uncovered pair table",
    "applications": [
        "Cross-browser, OS, and Python-version CI matrices",
        "Feature-flag combination smoke testing",
        "Hardware and codec compatibility test reduction",
    ],
    "limitations": [
        "Does not guarantee coverage of 3-way or higher-order interactions.",
        "Greedy ordering is compact but not always information-theoretically minimal.",
    ],
    "example_input": "4 factors (os, py, db, cache) with 3x3x3x2 = 54 full combos",
    "example_output": "Compact suite covering 100% of value pairs in far fewer rows",
}


def all_pairs(factors: dict[str, list[str]]) -> set[tuple[str, str, str, str]]:
    """Enumerate all required 2-way (key_a, val_a, key_b, val_b) pairs."""
    pairs: set[tuple[str, str, str, str]] = set()
    keys = list(factors)
    for k1, k2 in combinations(keys, 2):
        for v1 in factors[k1]:
            for v2 in factors[k2]:
                pairs.add((k1, v1, k2, v2))
    return pairs


def _row_pairs(row: dict[str, str], keys: list[str]) -> set[tuple[str, str, str, str]]:
    return {(k1, row[k1], k2, row[k2]) for k1, k2 in combinations(keys, 2)}


def generate_pairwise_suite(factors: dict[str, list[str]]) -> list[dict[str, str]]:
    """Build a greedy test suite covering every pairwise combination of factor values."""
    keys = list(factors)
    uncovered = all_pairs(factors)
    candidates = [dict(zip(keys, combo, strict=True)) for combo in product(*(factors[k] for k in keys))]
    suite: list[dict[str, str]] = []
    while uncovered:
        best_row = max(candidates, key=lambda r: len(_row_pairs(r, keys) & uncovered))
        covered = _row_pairs(best_row, keys) & uncovered
        if not covered:
            break
        suite.append(best_row)
        uncovered -= covered
    return suite


def pairwise_coverage(factors: dict[str, list[str]], suite: list[dict[str, str]]) -> float:
    """Compute fraction of all 2-way value pairs covered by suite."""
    required = all_pairs(factors)
    if not required:
        return 1.0
    keys = list(factors)
    seen: set[tuple[str, str, str, str]] = set()
    for row in suite:
        seen |= _row_pairs(row, keys)
    return len(seen & required) / len(required)


def run_experiment() -> dict:
    factors = {
        "os": ["linux", "windows", "macos"],
        "py": ["3.11", "3.12", "3.13"],
        "db": ["sqlite", "postgres", "mysql"],
        "cache": ["on", "off"],
    }
    full_count = 3 * 3 * 3 * 2
    suite = generate_pairwise_suite(factors)
    cov = pairwise_coverage(factors, suite)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"factor_sizes": {k: len(v) for k, v in factors.items()}},
        metrics={
            "full_cartesian_count": full_count,
            "pairwise_suite_count": len(suite),
            "pair_coverage": round(cov, 4),
            "compression_ratio": round(full_count / len(suite), 2),
        },
        observations=[
            f"Reduced {full_count} exhaustive configs to {len(suite)} rows at {cov * 100:.1f}% pair coverage.",
            f"Achieved {full_count / len(suite):.2f}x smaller CI test matrix via greedy set cover.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
