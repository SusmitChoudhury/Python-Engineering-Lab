"""Co-occurrence RAKE-style multi-word keyword phrase extractor."""

from __future__ import annotations

import re
from collections import Counter

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-009",
    "title": "Keyword Extractor",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Extract ranked multi-word keyphrases from raw prose using delimiter/stopword "
        "splitting and RAKE word-degree-to-frequency scoring."
    ),
    "explanation": (
        "Rapid Automatic Keyword Extraction (RAKE) splits text on punctuation and stopwords "
        "to form candidate phrases, scores each content word by deg(w)/freq(w) to favor "
        "words appearing in rich multi-word phrases, and sums scores per phrase."
    ),
    "time_complexity": "O(T + sum p^2) for candidate phrase lengths p",
    "space_complexity": "O(V + P) word stats and candidate phrases",
    "applications": [
        "Auto-tagging articles, tickets, and research abstracts",
        "Generating quick summary labels for log clusters",
        "Unsupervised keyphrase extraction without training corpora",
    ],
    "limitations": [
        "Very long unpunctuated phrases can accumulate inflated summed scores.",
        "Depends heavily on stopword list quality for each domain.",
    ],
    "example_input": "Short technical paragraph on indexing, B+-trees, and query planners",
    "example_output": "Top ranked multi-word keyphrases with RAKE scores",
}

_STOPWORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in", "is",
        "it", "of", "on", "or", "that", "the", "this", "to", "using", "with", "into",
    }
)
_CHUNK_RE = re.compile(r"[a-z0-9']+|[.,;:!?()\[\]]")


def extract_keywords(text: str, *, top_k: int = 5) -> list[tuple[str, float]]:
    """Return top_k (phrase, score) keyphrases computed via RAKE scoring."""
    raw_items = _CHUNK_RE.findall(text.lower())
    phrases: list[list[str]] = []
    cur: list[str] = []
    for item in raw_items:
        if item in _STOPWORDS or not item[0].isalnum():
            if cur:
                phrases.append(cur)
                cur = []
        else:
            cur.append(item)
    if cur:
        phrases.append(cur)

    freq: Counter[str] = Counter()
    deg: Counter[str] = Counter()
    for phrase in phrases:
        plen = len(phrase)
        for word in phrase:
            freq[word] += 1
            deg[word] += plen - 1
    word_score = {w: (deg[w] + freq[w]) / freq[w] for w in freq}

    phrase_scores: dict[str, float] = {}
    for phrase in phrases:
        key = " ".join(phrase)
        phrase_scores[key] = round(sum(word_score[w] for w in phrase), 3)

    ranked = sorted(phrase_scores.items(), key=lambda pair: (-pair[1], pair[0]))
    return ranked[:top_k]


def run_experiment() -> dict:
    doc = (
        "Relational database engines rely on buffer pool management and inverted index "
        "compression. A query cost estimator compares sequential table scan cost against "
        "btree index range lookups using selectivity estimates."
    )
    top = extract_keywords(doc, top_k=5)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"top_k": 5},
        metrics={
            "top_phrase": top[0][0] if top else None,
            "top_score": top[0][1] if top else 0.0,
            "keywords": [{"phrase": p, "score": s} for p, s in top],
        },
        observations=[
            f"Top extracted phrase '{top[0][0]}' scored {top[0][1]}.",
            "Word degree/frequency ratio surfaced domain-specific multi-word technical terms.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
