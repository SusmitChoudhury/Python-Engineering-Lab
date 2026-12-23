"""Rule-based English suffix stemmer inspired by Porter's multi-step reduction."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-008",
    "title": "Suffix Stemmer",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Reduce inflected English words (plurals, participles, derivational suffixes) "
        "to a shared canonical stem while guarding short root words from over-stemming."
    ),
    "explanation": (
        "Stemming merges morphological variants ('running', 'runs' -> 'run') to improve "
        "search recall and shrink index vocabulary. Ordered suffix rules check remaining "
        "stem length so short words like 'sing' or 'is' remain intact."
    ),
    "time_complexity": "O(L) per word",
    "space_complexity": "O(L) output string",
    "applications": [
        "Increasing lexical recall in inverted-index search",
        "Reducing vocabulary sparsity in TF-IDF and BM25",
        "Quick keyword grouping without lemmatization dictionaries",
    ],
    "limitations": [
        "Rule-based stems may not be valid English dictionary words.",
        "Does not handle irregular verbs such as 'went' -> 'go'.",
    ],
    "example_input": "Word families ['running','runs','runner'] and ['studies','studying','studied']",
    "example_output": "Reduced stems and vocabulary compression ratio",
}

_DERIV_RULES = (
    ("ational", "ate"),
    ("ization", "ize"),
    ("fulness", "ful"),
    ("ousness", "ous"),
    ("iveness", "ive"),
    ("ation", "ate"),
    ("ments", ""),
    ("ment", ""),
    ("ness", ""),
    ("able", ""),
    ("ible", ""),
    ("izer", "ize"),
    ("ers", ""),
    ("er", ""),
)


def stem_word(word: str) -> str:
    """Apply ordered English inflectional and derivational suffix stripping rules."""
    w = word.lower().strip()
    if len(w) <= 3:
        return w
    # Step 1: plurals
    if w.endswith("ies") and len(w) > 4:
        w = w[:-3] + "y"
    elif w.endswith("sses") or (w.endswith("es") and len(w) > 4 and w[-3] in "sxz"):
        w = w[:-2]
    elif w.endswith("s") and not w.endswith("ss"):
        w = w[:-1]
    # Step 2: tense/participle
    if w.endswith("ing") and len(w) > 5:
        base = w[:-3]
        if len(base) >= 2 and base[-1] == base[-2] and base[-1] not in "lsz":
            base = base[:-1]
        w = base
    elif w.endswith("ed") and len(w) > 4:
        base = w[:-2]
        if len(base) >= 2 and base[-1] == base[-2] and base[-1] not in "lsz":
            base = base[:-1]
        w = base
    # Step 3: derivational suffixes
    for suffix, repl in _DERIV_RULES:
        if w.endswith(suffix) and len(w) - len(suffix) + len(repl) >= 3:
            w = w[: -len(suffix)] + repl
            break
    if w.endswith("y") and len(w) > 3 and w[-2] not in "aeiou":
        w = w[:-1] + "i"
    return w


def run_experiment() -> dict:
    words = [
        "running", "runs", "runner", "studies", "studied", "studying",
        "indexes", "indexing", "indexed", "optimization", "happiness", "sing",
    ]
    stems = {w: stem_word(w) for w in words}
    unique_raw = len(set(words))
    unique_stemmed = len(set(stems.values()))
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"word_count": len(words)},
        metrics={
            "unique_before": unique_raw,
            "unique_after": unique_stemmed,
            "vocab_reduction_pct": round((1.0 - unique_stemmed / unique_raw) * 100.0, 2),
            "sample_stems": stems,
        },
        observations=[
            f"Stemming collapsed {unique_raw} surface forms into {unique_stemmed} stems.",
            "Short guard kept 'sing' intact while unifying doubled consonants like 'running'->'run'.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
