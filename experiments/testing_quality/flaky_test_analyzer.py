"""Historical pass/fail flakiness scorer using flip rate and Bernoulli variance."""

from __future__ import annotations

import itertools

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-008",
    "title": "Flaky Test Analyzer",
    "category": "testing_quality",
    "problem_statement": (
        "Score tests from historical CI pass/fail boolean traces to separate reliably "
        "passing, persistently broken, and intermittently flaky tests."
    ),
    "explanation": (
        "A test that fails 50% of runs or toggles frequently between adjacent commits is "
        "far more disruptive than one consistently red. Combining adjacent flip rate and "
        "normalized entropy/variance p*(1-p)*4 ranks flaky candidates cleanly in [0, 1]."
    ),
    "time_complexity": "O(T * R) for T tests and R runs each",
    "space_complexity": "O(T) summary records",
    "applications": [
        "Automated CI quarantine lists for intermittent tests",
        "Tracking test-suite reliability trends across releases",
        "Prioritizing root-cause investigation of race conditions",
    ],
    "limitations": [
        "True regressions during code churn can mimic a single state flip.",
        "Short histories (<5 runs) yield noisy flakiness estimates.",
    ],
    "example_input": "5 test histories across 10 CI runs",
    "example_output": "Ranked flakiness scores and classification labels",
}


def score_test_history(outcomes: list[bool]) -> dict[str, object]:
    """Compute pass rate, transition flip rate, flakiness score [0,1], and label."""
    if not outcomes:
        raise ValueError("outcomes must not be empty")
    n = len(outcomes)
    passes = sum(1 for ok in outcomes if ok)
    pass_rate = passes / n
    flips = sum(1 for a, b in itertools.pairwise(outcomes) if a != b)
    flip_rate = flips / (n - 1) if n > 1 else 0.0
    variance_norm = 4.0 * pass_rate * (1.0 - pass_rate)  # 1.0 at p=0.5, 0.0 at p=0 or 1
    flakiness = round(0.6 * flip_rate + 0.4 * variance_norm, 4)
    if pass_rate == 1.0:
        label = "stable_pass"
    elif pass_rate == 0.0:
        label = "always_fail"
    elif flips >= 2:
        label = "flaky"
    else:
        label = "transitioned"
    return {
        "runs": n,
        "pass_rate": round(pass_rate, 4),
        "flips": flips,
        "flip_rate": round(flip_rate, 4),
        "flakiness": flakiness,
        "label": label,
    }


def analyze_suite(histories: dict[str, list[bool]]) -> list[dict[str, object]]:
    """Score all tests and return rows sorted descending by flakiness."""
    rows = [{"test": name, **score_test_history(runs)} for name, runs in histories.items()]
    rows.sort(key=lambda r: float(r["flakiness"]), reverse=True)
    return rows


def run_experiment() -> dict:
    histories = {
        "test_auth_token": [True] * 10,
        "test_broken_migration": [False] * 10,
        "test_async_timeout": [True, False, True, False, True, True, False, True, False, True],
        "test_retry_jitter": [True, True, False, True, True, False, True, True, True, False],
        "test_new_feature": [False, False, False, True, True, True, True, True, True, True],
    }
    ranked = analyze_suite(histories)
    flaky_count = sum(1 for r in ranked if r["label"] == "flaky")
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"tests": len(histories), "runs_per_test": 10},
        metrics={
            "flaky_detected": flaky_count,
            "top_flaky_test": ranked[0]["test"],
            "top_flakiness_score": ranked[0]["flakiness"],
            "stable_pass_score": next(r["flakiness"] for r in ranked if r["test"] == "test_auth_token"),
        },
        observations=[
            f"Identified {flaky_count} flaky tests; worst offender was {ranked[0]['test']} ({ranked[0]['flakiness']}).",
            "Single-transition fix history was distinguished from chronic intermittent failures.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
