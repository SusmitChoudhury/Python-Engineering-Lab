"""Weighted multi-metric repository quality scorecard and letter-grade aggregator."""

from __future__ import annotations

from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-031",
    "title": "Quality Scorecard",
    "category": "testing_quality",
    "problem_statement": (
        "Combine normalized code-quality signals (test coverage, mutation score, type hints, "
        "docstrings, complexity, flake rate) into a weighted 0-100 index and letter grade."
    ),
    "explanation": (
        "No single metric captures engineering health. Weighted aggregation lets teams "
        "express priorities explicitly while flagging any single critical dimension below "
        "its minimum floor regardless of a strong composite average."
    ),
    "time_complexity": "O(M) for M quality metrics",
    "space_complexity": "O(M) normalized breakdown map",
    "applications": [
        "Release-readiness dashboards across multiple repositories",
        "Tracking engineering quality trends quarter over quarter",
        "Enforcing non-negotiable floors alongside weighted averages",
    ],
    "limitations": [
        "Weights reflect team judgment rather than universal objective truth.",
        "Goodhart's law applies if engineers game individual metrics.",
    ],
    "example_input": "6 quality signals for candidate service release",
    "example_output": "Composite score (0-100), letter grade, and floor-gate breaches",
}

DEFAULT_WEIGHTS: dict[str, float] = {
    "line_coverage": 0.25,
    "mutation_score": 0.20,
    "type_coverage": 0.15,
    "docstring_coverage": 0.10,
    "complexity_health": 0.15,
    "stability_rate": 0.15,
}


def compute_quality_scorecard(
    scores: dict[str, float],
    *,
    weights: dict[str, float] | None = None,
    floors: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Compute weighted 0-100 quality index, letter grade, and floor breaches."""
    wmap = weights or DEFAULT_WEIGHTS
    total_w = sum(wmap.values())
    if total_w <= 0:
        raise ValueError("weights must sum to a positive value")
    weighted = 0.0
    for key, weight in wmap.items():
        val = max(0.0, min(1.0, scores.get(key, 0.0)))
        weighted += val * (weight / total_w)
    index = round(weighted * 100.0, 2)
    breaches = [k for k, min_val in (floors or {}).items() if scores.get(k, 0.0) < min_val]
    if breaches or index < 60.0:
        grade = "F" if index < 60.0 else "C"
    elif index >= 90.0:
        grade = "A"
    elif index >= 80.0:
        grade = "B"
    elif index >= 70.0:
        grade = "C"
    else:
        grade = "D"
    return {"index": index, "grade": grade, "floor_breaches": sorted(breaches), "passing": not breaches and index >= 70.0}


def run_experiment() -> dict:
    strong_repo = {
        "line_coverage": 0.92,
        "mutation_score": 0.84,
        "type_coverage": 0.95,
        "docstring_coverage": 0.88,
        "complexity_health": 0.90,
        "stability_rate": 0.98,
    }
    weak_repo = {
        "line_coverage": 0.88,
        "mutation_score": 0.42,
        "type_coverage": 0.70,
        "docstring_coverage": 0.65,
        "complexity_health": 0.80,
        "stability_rate": 0.90,
    }
    floors = {"line_coverage": 0.75, "mutation_score": 0.60}
    res_strong = compute_quality_scorecard(strong_repo, floors=floors)
    res_weak = compute_quality_scorecard(weak_repo, floors=floors)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"metrics": len(DEFAULT_WEIGHTS), "floors": floors},
        metrics={
            "strong_index": res_strong["index"],
            "strong_grade": res_strong["grade"],
            "weak_index": res_weak["index"],
            "weak_grade": res_weak["grade"],
            "weak_breaches": res_weak["floor_breaches"],
        },
        observations=[
            f"Healthy repo scored {res_strong['index']} (grade {res_strong['grade']}).",
            f"Weak repo scored {res_weak['index']} but failed floor gate on {res_weak['floor_breaches']}.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
