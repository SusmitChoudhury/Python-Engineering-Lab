"""Unicode-aware text normalization, tokenization, and stopword filtering pipeline."""

from __future__ import annotations

import re
import unicodedata

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-001",
    "title": "Tokenizer Pipeline",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Normalize raw Unicode text with NFKC folding, optional accent stripping, "
        "lowercasing, regex word tokenization, and stopword/length filtering."
    ),
    "explanation": (
        "Consistent tokenization underpins search, indexing, and NLP scoring. NFKC "
        "merges compatibility variants (like full-width letters), NFD strips combining "
        "marks for accent-insensitive matching, and stopword removal trims noise."
    ),
    "time_complexity": "O(N) in input characters",
    "space_complexity": "O(N) for normalized string and token list",
    "applications": [
        "Preprocessing documents for inverted indexes and TF-IDF search",
        "Normalizing multilingual user queries for deduplication",
        "Preparing clean token streams for n-gram language models",
    ],
    "limitations": [
        "Regex word splitting does not segment unspaced scripts such as Chinese or Japanese.",
        "Aggressive accent stripping can conflate distinct words in some languages.",
    ],
    "example_input": "Mixed-case accented text with punctuation and English stopwords",
    "example_output": "Cleaned normalized tokens and reduction ratio",
}

DEFAULT_STOPWORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has", "he",
        "in", "is", "it", "its", "of", "on", "that", "the", "to", "was", "were", "will", "with",
    }
)
_WORD_RE = re.compile(r"[a-z0-9]+(?:'[a-z0-9]+)?")


def normalize_text(text: str, *, strip_accents: bool = True) -> str:
    """Apply NFKC normalization, optional combining-mark removal, and lowercasing."""
    norm = unicodedata.normalize("NFKC", text)
    if strip_accents:
        norm = "".join(ch for ch in unicodedata.normalize("NFD", norm) if not unicodedata.combining(ch))
    return norm.lower()


def tokenize_pipeline(
    text: str,
    *,
    strip_accents: bool = True,
    remove_stopwords: bool = True,
    stopwords: frozenset[str] = DEFAULT_STOPWORDS,
    min_len: int = 2,
) -> list[str]:
    """Normalize, extract word tokens, and filter short/stopword tokens."""
    norm = normalize_text(text, strip_accents=strip_accents)
    tokens = _WORD_RE.findall(norm)
    out: list[str] = []
    for tok in tokens:
        if len(tok) < min_len:
            continue
        if remove_stopwords and tok in stopwords:
            continue
        out.append(tok)
    return out


def run_experiment() -> dict:
    sample = "The Cafe Resume was updated for Python 3.13! It is faster, cleaner, and reliable."
    raw = tokenize_pipeline(sample, remove_stopwords=False, min_len=1)
    clean = tokenize_pipeline(sample, remove_stopwords=True, min_len=2)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"strip_accents": True, "remove_stopwords": True, "min_len": 2},
        metrics={
            "raw_token_count": len(raw),
            "filtered_token_count": len(clean),
            "reduction_pct": round((1.0 - len(clean) / len(raw)) * 100.0, 2),
            "sample_tokens": clean[:6],
        },
        observations=[
            f"Pipeline reduced {len(raw)} raw tokens to {len(clean)} content tokens.",
            "NFKC+NFD folding normalized punctuation and accents prior to stopword filtering.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
