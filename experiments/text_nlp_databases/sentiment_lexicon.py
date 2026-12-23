"""Lexicon-based sentiment polarity scorer with negation-window and intensifier handling."""

from __future__ import annotations

import re

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-012",
    "title": "Sentiment Lexicon",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Classify short English reviews into positive, neutral, or negative sentiment "
        "using a weighted lexicon with negation inversion and booster multipliers."
    ),
    "explanation": (
        "Simple word counting fails on phrases like 'not good'. Tracking a sliding "
        "negation window (flips polarity sign) and intensifier modifiers (scales magnitude "
        "by 1.5x) handles common compositional cues deterministically."
    ),
    "time_complexity": "O(T) in input tokens",
    "space_complexity": "O(1) extra space beyond fixed lexicons",
    "applications": [
        "Fast offline triage of user feedback and bug reports",
        "Zero-dependency baseline before fine-tuned classifiers",
        "Highlighting negation polarity flips in explainable NLP demos",
    ],
    "limitations": [
        "Lexicons struggle with sarcasm, irony, and domain-specific jargon.",
        "Fixed negation window can misfire across clause boundaries.",
    ],
    "example_input": "4 reviews including 'not very reliable' and 'extremely fast'",
    "example_output": "Polarity scores, labels, and classification accuracy",
}

_LEXICON = {
    "fast": 1.0, "clean": 1.0, "reliable": 1.2, "great": 1.5, "excellent": 1.8,
    "love": 1.6, "smooth": 1.0, "helpful": 1.1, "good": 1.0, "easy": 0.9,
    "slow": -1.0, "broken": -1.5, "crash": -1.6, "buggy": -1.3, "bad": -1.0,
    "awful": -1.8, "hate": -1.6, "confusing": -1.1, "flaky": -1.2, "poor": -1.2,
}
_NEGATIONS = frozenset({"not", "never", "no", "hardly", "barely", "neither"})
_INTENSIFIERS = frozenset({"very", "extremely", "really", "super", "highly"})
_TOKEN_RE = re.compile(r"[a-z]+")


def score_sentiment(text: str, *, neg_window: int = 3) -> dict[str, object]:
    """Compute lexicon sentiment score normalized by tanh-like bound and label."""
    tokens = _TOKEN_RE.findall(text.lower())
    total = 0.0
    neg_countdown = 0
    boost = 1.0
    hits = 0
    for tok in tokens:
        if tok in _NEGATIONS:
            neg_countdown = neg_window
            continue
        if tok in _INTENSIFIERS:
            boost = 1.5
            continue
        if tok in _LEXICON:
            val = _LEXICON[tok] * boost
            if neg_countdown > 0:
                val = -val * 0.9
            total += val
            hits += 1
            boost = 1.0
        if neg_countdown > 0:
            neg_countdown -= 1
    normalized = total / (abs(total) + 1.5) if hits else 0.0
    label = "positive" if normalized > 0.15 else ("negative" if normalized < -0.15 else "neutral")
    return {"raw_score": round(total, 3), "polarity": round(normalized, 4), "label": label, "hits": hits}


def run_experiment() -> dict:
    samples = [
        ("The release is extremely fast and clean.", "positive"),
        ("This build is not very reliable and feels slow.", "negative"),
        ("Setup finished on Tuesday at noon.", "neutral"),
        ("Not bad at all, actually really helpful.", "positive"),
    ]
    results = [(exp, score_sentiment(txt)) for txt, exp in samples]
    correct = sum(1 for exp, res in results if res["label"] == exp)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"neg_window": 3, "samples": len(samples)},
        metrics={
            "accuracy": round(correct / len(samples), 4),
            "correct": correct,
            "labels": [res["label"] for _, res in results],
        },
        observations=[
            f"Classified {correct}/{len(samples)} sentences accurately including double negation.",
            "Negation window inverted 'not bad' to positive and 'not very reliable' to negative.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
