"""Term-frequency weighted extractive sentence summarizer preserving document order."""

from __future__ import annotations

import re
from collections import Counter

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-011",
    "title": "Extractive Summary",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Select the top-k most informative sentences from a document using normalized "
        "non-stopword term frequencies and emit them in original reading order."
    ),
    "explanation": (
        "Extractive summarization scores each sentence by the average normalized frequency "
        "of its content words (avoiding raw length bias), picks the highest-scoring k "
        "sentences, and restores original order to preserve narrative coherence."
    ),
    "time_complexity": "O(S + T) for S sentences and T tokens",
    "space_complexity": "O(V + S)",
    "applications": [
        "Generating quick snippets for search-engine result previews",
        "Condensing release notes or incident postmortems offline",
        "Deterministic baseline for evaluating abstractive summarizers",
    ],
    "limitations": [
        "Redundant sentences covering the same topic may both be selected.",
        "Extractive snippets cannot paraphrase or resolve dangling pronouns.",
    ],
    "example_input": "5-sentence paragraph summarized to top_k=2 sentences",
    "example_output": "Ordered 2-sentence summary and character compression ratio",
}

_STOP = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in", "is",
        "it", "of", "on", "or", "that", "the", "this", "to", "was", "with", "also",
    }
)
_WORD_RE = re.compile(r"[a-z0-9]+")
_SENT_RE = re.compile(r"(?<=[.!?])\s+")


def summarize(text: str, *, max_sentences: int = 2) -> list[str]:
    """Return up to max_sentences highest-scoring sentences in original order."""
    sentences = [s.strip() for s in _SENT_RE.split(text.strip()) if s.strip()]
    if len(sentences) <= max_sentences:
        return sentences
    sent_tokens = [[w for w in _WORD_RE.findall(s.lower()) if w not in _STOP] for s in sentences]
    freq = Counter(w for toks in sent_tokens for w in toks)
    if not freq:
        return sentences[:max_sentences]
    peak = max(freq.values())
    weights = {w: c / peak for w, c in freq.items()}

    scored: list[tuple[float, int]] = []
    for idx, toks in enumerate(sent_tokens):
        avg = sum(weights[w] for w in toks) / len(toks) if toks else 0.0
        scored.append((avg, idx))
    chosen_idx = sorted(idx for _, idx in sorted(scored, key=lambda p: (-p[0], p[1]))[:max_sentences])
    return [sentences[i] for i in chosen_idx]


def run_experiment() -> dict:
    article = (
        "Database storage engines organize records into fixed-size pages inside a buffer pool. "
        "It was a sunny Tuesday morning in the office. "
        "When the buffer pool fills, an LRU eviction policy chooses a clean or flushed page. "
        "B-plus tree indexes link leaf pages sequentially to accelerate database range queries. "
        "Engineers often enjoy coffee during code reviews."
    )
    summary = summarize(article, max_sentences=2)
    ratio = round(len(" ".join(summary)) / len(article), 3)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"max_sentences": 2},
        metrics={
            "summary_sentences": len(summary),
            "compression_ratio": ratio,
            "summary_text": " ".join(summary),
        },
        observations=[
            f"Reduced 5 sentences to 2 high-signal sentences ({ratio * 100:.1f}% of original length).",
            "Off-topic filler sentences were scored out via normalized content-term weighting.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
