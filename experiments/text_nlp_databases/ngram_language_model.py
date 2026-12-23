"""Laplace-smoothed bigram language model with log-probability perplexity scoring."""

from __future__ import annotations

import math
from collections import Counter

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-002",
    "title": "N-Gram Language Model",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Train an add-k (Laplace) smoothed bigram language model over tokenized sentences "
        "and evaluate held-out sentence perplexity."
    ),
    "explanation": (
        "Maximum-likelihood n-grams assign zero probability to unseen word transitions. "
        "Add-k smoothing adds pseudo-counts across the vocabulary so every transition has "
        "positive probability, enabling finite perplexity PP = exp(-sum(log p) / N)."
    ),
    "time_complexity": "O(T) training tokens, O(L) scoring sentence length L",
    "space_complexity": "O(V + B) for unigram and bigram count tables",
    "applications": [
        "Fast baseline language identification and anomaly detection",
        "Scoring OCR or speech-recognition candidate transcripts",
        "Teaching cross-entropy and smoothing fundamentals",
    ],
    "limitations": [
        "Laplace smoothing over-allocates probability mass on large vocabularies.",
        "Bigram context captures only one preceding token.",
    ],
    "example_input": "Mini corpus of 6 software sentences vs in-domain and out-of-domain tests",
    "example_output": "Vocab size, in-domain vs out-of-domain perplexity",
}

BOS = "<s>"
EOS = "</s>"


class BigramLanguageModel:
    """Add-k smoothed bigram LM over lowercase whitespace tokens."""

    def __init__(self, smoothing: float = 1.0) -> None:
        self.smoothing = smoothing
        self.unigrams: Counter[str] = Counter()
        self.bigrams: Counter[tuple[str, str]] = Counter()
        self.vocab: set[str] = set()

    def fit(self, sentences: list[str]) -> None:
        for sent in sentences:
            toks = [BOS, *sent.lower().split(), EOS]
            self.vocab.update(toks)
            for idx in range(len(toks) - 1):
                self.unigrams[toks[idx]] += 1
                self.bigrams[(toks[idx], toks[idx + 1])] += 1

    def prob(self, prev_word: str, word: str) -> float:
        vocab_size = max(1, len(self.vocab))
        num = self.bigrams[(prev_word, word)] + self.smoothing
        den = self.unigrams[prev_word] + self.smoothing * vocab_size
        return num / den

    def perplexity(self, sentence: str) -> float:
        toks = [BOS, *sentence.lower().split(), EOS]
        log_sum = 0.0
        steps = len(toks) - 1
        for idx in range(steps):
            log_sum += math.log(self.prob(toks[idx], toks[idx + 1]))
        return math.exp(-log_sum / steps)


def run_experiment() -> dict:
    corpus = [
        "python code runs fast tests",
        "fast tests catch code bugs",
        "clean code passes unit tests",
        "unit tests verify python code",
        "python tools build clean software",
        "clean software runs fast tests",
    ]
    lm = BigramLanguageModel(smoothing=0.5)
    lm.fit(corpus)
    in_domain = lm.perplexity("python code passes fast tests")
    out_domain = lm.perplexity("banana rocket ocean zebra")
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"smoothing_k": 0.5, "train_sentences": len(corpus)},
        metrics={
            "vocab_size": len(lm.vocab),
            "bigram_types": len(lm.bigrams),
            "in_domain_perplexity": round(in_domain, 3),
            "out_domain_perplexity": round(out_domain, 3),
        },
        observations=[
            f"In-domain sentence achieved perplexity {in_domain:.2f} vs {out_domain:.2f} out-of-domain.",
            "Add-k smoothing assigned finite probabilities to unseen transitions cleanly.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
