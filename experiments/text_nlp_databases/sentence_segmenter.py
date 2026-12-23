"""Abbreviation- and decimal-aware rule-based sentence boundary segmenter."""

from __future__ import annotations

import re

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-010",
    "title": "Sentence Segmenter",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Split prose into sentences on terminal punctuation (.!?) without breaking on "
        "common abbreviations (Dr., e.g., i.e., vs.), initials, or decimal numbers."
    ),
    "explanation": (
        "Naive text.split('.') shatters titles, ellipses, versions, and floating-point "
        "numbers. Protecting known abbreviation tokens and checking whether the following "
        "character starts a new capitalized sentence handles most English technical text."
    ),
    "time_complexity": "O(N) in input characters",
    "space_complexity": "O(N) for segmented sentence list",
    "applications": [
        "Preprocessing documents for extractive summarization and QA",
        "Chunking knowledge-base prose for embedding pipelines",
        "Readability and sentence-length analytics",
    ],
    "limitations": [
        "All-lowercase informal chat messages lack capitalization cues.",
        "Fixed abbreviation list may miss specialized legal or medical titles.",
    ],
    "example_input": "Paragraph containing Dr., e.g., version 3.13, and exclamation/question marks",
    "example_output": "Exact list of segmented sentences without false breaks",
}

_ABBREVS = frozenset(
    {
        "mr", "mrs", "ms", "dr", "prof", "sr", "jr", "vs", "etc", "e.g", "i.e",
        "fig", "eq", "no", "vol", "inc", "ltd", "st", "jan", "feb", "dec",
    }
)
_BOUNDARY_RE = re.compile(r"([.!?]+)(\s+)(?=[\"'(]*[A-Z0-9])")


def split_sentences(text: str) -> list[str]:
    """Split text into sentences while preserving common abbreviations and decimals."""
    cleaned = " ".join(text.strip().split())
    if not cleaned:
        return []
    sentences: list[str] = []
    start = 0
    for match in _BOUNDARY_RE.finditer(cleaned):
        punct = match.group(1)
        end_pos = match.start(1) + len(punct)
        if punct == ".":
            prefix = cleaned[start : match.start(1)]
            last_word = prefix.split()[-1].strip("\"'(").lower() if prefix.split() else ""
            if last_word in _ABBREVS:
                continue
            if len(last_word) == 1 and last_word.isalpha():
                continue
            if "." in last_word and last_word.replace(".", "").isalpha():
                continue
        sentence = cleaned[start:end_pos].strip()
        if sentence:
            sentences.append(sentence)
        start = match.end()
    tail = cleaned[start:].strip()
    if tail:
        sentences.append(tail)
    return sentences


def run_experiment() -> dict:
    prose = (
        "Dr. Ada Lovelace tested Python 3.13 vs. earlier releases! "
        "It handled e.g. decimal values like 99.5% cleanly. "
        "Did Mr. Babbage approve the results? Yes, he did."
    )
    sents = split_sentences(prose)
    naive = [s for s in prose.split(".") if s.strip()]
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"prose_chars": len(prose)},
        metrics={
            "segmented_count": len(sents),
            "naive_dot_split_count": len(naive),
            "avoided_false_splits": len(naive) - len(sents),
        },
        observations=[
            f"Rule-based segmenter produced {len(sents)} exact sentences vs {len(naive)} naive dot splits.",
            "Preserved Dr., vs., e.g., Mr., and decimal numbers like 3.13 and 99.5%.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
