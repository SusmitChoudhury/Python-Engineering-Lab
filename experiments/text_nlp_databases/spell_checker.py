"""Norvig-style edit-distance candidate spell checker with unigram frequency priors."""

from __future__ import annotations

import re
from collections import Counter

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-006",
    "title": "Spell Checker",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Correct misspelled tokens by generating edit-distance 1 and 2 candidates "
        "(delete, transpose, replace, insert) and picking the highest-frequency known word."
    ),
    "explanation": (
        "Peter Norvig's classic noisy-channel spell checker ranks valid dictionary words "
        "in preference order: exact match, edit-1, edit-2, breaking ties by corpus unigram "
        "probability P(word) = count(word) / total."
    ),
    "time_complexity": "O(L * A) for edit-1, O((L * A)^2) worst-case edit-2",
    "space_complexity": "O(V) dictionary Counter",
    "applications": [
        "Did-you-mean suggestions for CLI flags and search bars",
        "Lightweight post-processing for OCR output",
        "Demonstrating Bayesian noisy-channel modeling concisely",
    ],
    "limitations": [
        "Context-free correction cannot catch real-word typos like 'form' vs 'from'.",
        "Edit-2 search grows quadratically on long unfamiliar tokens.",
    ],
    "example_input": "Misspelled words 'speling', 'korrectud', 'algorthm'",
    "example_output": "Corrected words ranked by unigram corpus frequency",
}

_LETTERS = "abcdefghijklmnopqrstuvwxyz"
_WORD_RE = re.compile(r"[a-z]+")


class SpellChecker:
    """Frequency-ranked Norvig edit-distance spell checker."""

    def __init__(self, text_corpus: str) -> None:
        self.counts = Counter(_WORD_RE.findall(text_corpus.lower()))
        self.total = sum(self.counts.values()) or 1

    def probability(self, word: str) -> float:
        return self.counts[word] / self.total

    @staticmethod
    def edits1(word: str) -> set[str]:
        splits = [(word[:i], word[i:]) for i in range(len(word) + 1)]
        deletes = [a + b[1:] for a, b in splits if b]
        transposes = [a + b[1] + b[0] + b[2:] for a, b in splits if len(b) > 1]
        replaces = [a + c + b[1:] for a, b in splits if b for c in _LETTERS]
        inserts = [a + c + b for a, b in splits for c in _LETTERS]
        return set(deletes + transposes + replaces + inserts)

    def known(self, words: set[str]) -> set[str]:
        return {w for w in words if w in self.counts}

    def candidates(self, word: str) -> set[str]:
        if word in self.counts:
            return {word}
        ed1 = self.edits1(word)
        known1 = self.known(ed1)
        if known1:
            return known1
        ed2 = {e2 for e1 in ed1 for e2 in self.edits1(e1)}
        known2 = self.known(ed2)
        return known2 or {word}

    def correct(self, word: str) -> str:
        low = word.lower()
        return max(self.candidates(low), key=self.probability)


def run_experiment() -> dict:
    corpus = (
        "spelling algorithm python benchmark search index database testing quality "
        "spelling algorithm python testing index corrected spelling corrected "
        "python algorithm benchmark database search quality"
    )
    checker = SpellChecker(corpus)
    probes = {"speling": "spelling", "korrected": "corrected", "algorthm": "algorithm", "pythn": "python"}
    predictions = {bad: checker.correct(bad) for bad in probes}
    exact = sum(1 for k, expected in probes.items() if predictions[k] == expected)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"vocab_size": len(checker.counts), "probes": len(probes)},
        metrics={
            "accuracy": round(exact / len(probes), 4),
            "exact_matches": exact,
            "predictions": predictions,
        },
        observations=[
            f"Corrected {exact}/{len(probes)} test misspellings via edit-1/edit-2 lookup.",
            "Unigram frequency priors selected the dominant known dictionary candidate.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
