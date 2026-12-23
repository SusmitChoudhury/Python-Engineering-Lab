"""Probability calibration diagnostics: Brier score, ECE, and reliability bins."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "ML-023",
    "title": "Brier Score & Reliability Calibration",
    "category": "ml_engineering",
    "problem_statement": (
        "Measure whether predicted binary probabilities align with empirical event rates "
        "using Brier score, Expected Calibration Error (ECE), and reliability bins."
    ),
    "explanation": (
        "Brier score computes mean squared error (p - y)^2. Reliability binning partitions "
        "[0, 1] into equal-width confidence bins, comparing mean predicted probability "
        "against observed positive frequency to compute sample-weighted ECE."
    ),
    "time_complexity": "O(n) across probability samples and fixed bin count",
    "space_complexity": "O(b) reliability bin summaries",
    "applications": [
        "Risk and credit default probability validation",
        "Medical diagnostic confidence auditing",
        "Detecting overconfident neural or boosted classifiers",
    ],
    "limitations": [
        "Equal-width ECE varies with bin count and can hide sparse-bin variance.",
        "Brier score blends calibration and sharpness (refinement) into one scalar.",
    ],
    "example_input": "500 binary outcomes paired with calibrated vs overconfident probabilities",
    "example_output": "Lower Brier and ECE for calibrated model than overconfident model",
}


def brier_score(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    yt = np.asarray(y_true, dtype=float)
    yp = np.clip(np.asarray(y_prob, dtype=float), 0.0, 1.0)
    return float(np.mean((yp - yt) ** 2))


def reliability_diagram(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    n_bins: int = 10,
) -> tuple[list[dict[str, float | int]], float]:
    yt = np.asarray(y_true, dtype=float)
    yp = np.clip(np.asarray(y_prob, dtype=float), 0.0, 1.0)
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    bins: list[dict[str, float | int]] = []
    ece = 0.0
    n = max(len(yt), 1)
    for idx in range(n_bins):
        lo, hi = edges[idx], edges[idx + 1]
        mask = (yp >= lo) & (yp <= hi if idx == n_bins - 1 else yp < hi)
        count = int(np.sum(mask))
        if count == 0:
            continue
        conf = float(np.mean(yp[mask]))
        acc = float(np.mean(yt[mask]))
        ece += (count / n) * abs(acc - conf)
        bins.append(
            {
                "bin_low": round(float(lo), 2),
                "bin_high": round(float(hi), 2),
                "count": count,
                "mean_prob": round(conf, 4),
                "empirical_rate": round(acc, 4),
            }
        )
    return bins, float(ece)


def run_experiment() -> dict:
    rng = np.random.default_rng(23)
    logits = rng.normal(0.0, 1.6, size=500)
    true_p = 1.0 / (1.0 + np.exp(-logits))
    y = (rng.random(500) < true_p).astype(int)
    overconf_p = 1.0 / (1.0 + np.exp(-3.0 * logits))

    brier_cal = brier_score(y, true_p)
    brier_over = brier_score(y, overconf_p)
    bins_cal, ece_cal = reliability_diagram(y, true_p, n_bins=10)
    _, ece_over = reliability_diagram(y, overconf_p, n_bins=10)
    return build_result(
        task_id="ML-023",
        title=str(EXPERIMENT_META["title"]),
        parameters={"samples": 500, "n_bins": 10},
        metrics={
            "calibrated_brier": round(brier_cal, 4),
            "overconfident_brier": round(brier_over, 4),
            "calibrated_ece": round(ece_cal, 4),
            "overconfident_ece": round(ece_over, 4),
            "non_empty_bins": len(bins_cal),
        },
        observations=[
            f"Calibrated probabilities scored ECE={ece_cal:.4f} vs overconfident ECE={ece_over:.4f}.",
            "Brier score penalized sharp-but-miscalibrated logits substantially.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
