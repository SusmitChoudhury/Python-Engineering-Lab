"""Baseline vs candidate latency regression gate using median and relative delta."""

from __future__ import annotations

import statistics

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-017",
    "title": "Regression Gate",
    "category": "testing_quality",
    "problem_statement": (
        "Compare baseline and candidate latency distributions to decide whether a change "
        "passes, warns, or fails a configurable percentage regression gate."
    ),
    "explanation": (
        "Comparing means is sensitive to single OS scheduling spikes. Using medians and "
        "an absolute floor (min_delta_ms) avoids false alarms on sub-millisecond noise "
        "while reliably blocking meaningful slowdowns."
    ),
    "time_complexity": "O(n log n) for median/percentile sorting",
    "space_complexity": "O(n)",
    "applications": [
        "Automated PR benchmark checks on hot serialization paths",
        "Release gating against historical p50 latency baselines",
        "Detecting accidental O(n^2) slowdowns early in CI",
    ],
    "limitations": [
        "Small sample sizes (<10) inflate uncertainty under noisy CI runners.",
        "Median gates can miss tail-latency regressions; pair with p95 budgets.",
    ],
    "example_input": "Baseline latencies (~10ms) vs minor drift (~10.4ms) and regression (~13.5ms)",
    "example_output": "Verdict (pass/warn/fail), delta %, and delta ms",
}


def evaluate_regression(
    baseline_ms: list[float],
    candidate_ms: list[float],
    *,
    warn_pct: float = 5.0,
    fail_pct: float = 15.0,
    min_delta_ms: float = 0.25,
) -> dict[str, object]:
    """Evaluate candidate vs baseline median latency against warn/fail thresholds."""
    if not baseline_ms or not candidate_ms:
        raise ValueError("baseline_ms and candidate_ms must be non-empty")
    base_med = statistics.median(baseline_ms)
    cand_med = statistics.median(candidate_ms)
    delta_ms = cand_med - base_med
    delta_pct = (delta_ms / base_med) * 100.0 if base_med > 0 else 0.0
    if delta_ms >= min_delta_ms and delta_pct >= fail_pct:
        verdict = "fail"
    elif delta_ms >= min_delta_ms and delta_pct >= warn_pct:
        verdict = "warn"
    else:
        verdict = "pass"
    return {
        "baseline_median_ms": round(base_med, 3),
        "candidate_median_ms": round(cand_med, 3),
        "delta_ms": round(delta_ms, 3),
        "delta_pct": round(delta_pct, 2),
        "verdict": verdict,
    }


def run_experiment() -> dict:
    baseline = [10.0, 10.2, 9.9, 10.1, 10.3, 9.8, 10.0]
    noise = [10.2, 10.3, 10.1, 10.4, 10.0, 10.2, 10.1]
    warn_cand = [10.8, 10.9, 10.7, 11.0, 10.8, 10.9, 10.8]
    slow_cand = [13.5, 13.7, 13.2, 14.0, 13.6, 13.4, 13.8]
    res_noise = evaluate_regression(baseline, noise)
    res_warn = evaluate_regression(baseline, warn_cand)
    res_slow = evaluate_regression(baseline, slow_cand)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"warn_pct": 5.0, "fail_pct": 15.0, "min_delta_ms": 0.25},
        metrics={
            "noise_verdict": res_noise["verdict"],
            "warn_verdict": res_warn["verdict"],
            "slow_verdict": res_slow["verdict"],
            "slow_delta_pct": res_slow["delta_pct"],
        },
        observations=[
            f"Noise candidate returned '{res_noise['verdict']}' ({res_noise['delta_pct']}%).",
            f"Warn candidate returned '{res_warn['verdict']}'; slowdown failed at +{res_slow['delta_pct']}%.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
