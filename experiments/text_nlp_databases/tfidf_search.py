"""TF-IDF sparse vectorizer and cosine similarity top-k document search engine."""

from __future__ import annotations

import math
import re
from collections import Counter

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-003",
    "title": "TF-IDF Search",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Build a sparse TF-IDF document matrix using smoothed IDF weights and rank "
        "documents against free-text queries by cosine similarity."
    ),
    "explanation": (
        "Term frequency boosts words repeated in a document while inverse document "
        "frequency down-weights ubiquitous terms. Normalizing sparse dicts and taking "
        "their dot product produces exact cosine similarity in [0, 1]."
    ),
    "time_complexity": "O(N * L) fit, O(N * |Q|) sparse query scoring",
    "space_complexity": "O(sum unique terms per document)",
    "applications": [
        "Lightweight FAQ, notes, and documentation search",
        "Baseline retrieval stage before neural rerankers",
        "Measuring lexical overlap between tickets or PR descriptions",
    ],
    "limitations": [
        "Bag-of-words representation ignores word order and synonymy.",
        "Linear scan over all documents slows at millions of records.",
    ],
    "example_input": "5 short engineering docs queried with 'python async semaphore'",
    "example_output": "Top-k ranked (doc_id, cosine_score) pairs",
}

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


class TfidfSearchEngine:
    """Sparse pure-Python TF-IDF indexer and cosine similarity ranker."""

    def __init__(self, documents: dict[str, str]) -> None:
        self.doc_ids = list(documents)
        self.idf: dict[str, float] = {}
        self.vectors: dict[str, dict[str, float]] = {}
        self._fit(documents)

    def _fit(self, documents: dict[str, str]) -> None:
        n_docs = len(documents)
        df: Counter[str] = Counter()
        tf_maps: dict[str, Counter[str]] = {}
        for doc_id, text in documents.items():
            counts = Counter(_tokenize(text))
            tf_maps[doc_id] = counts
            for term in counts:
                df[term] += 1
        self.idf = {term: math.log((1.0 + n_docs) / (1.0 + freq)) + 1.0 for term, freq in df.items()}
        for doc_id, counts in tf_maps.items():
            self.vectors[doc_id] = self._normalize({t: c * self.idf[t] for t, c in counts.items()})

    @staticmethod
    def _normalize(vec: dict[str, float]) -> dict[str, float]:
        norm = math.sqrt(sum(v * v for v in vec.values()))
        return {k: v / norm for k, v in vec.items()} if norm > 0 else {}

    def search(self, query: str, *, top_k: int = 3) -> list[tuple[str, float]]:
        q_counts = Counter(_tokenize(query))
        q_vec = self._normalize({t: c * self.idf[t] for t, c in q_counts.items() if t in self.idf})
        if not q_vec:
            return []
        scores: list[tuple[str, float]] = []
        for doc_id, d_vec in self.vectors.items():
            dot = sum(w * d_vec.get(t, 0.0) for t, w in q_vec.items())
            if dot > 0:
                scores.append((doc_id, round(dot, 4)))
        scores.sort(key=lambda pair: (-pair[1], pair[0]))
        return scores[:top_k]


def run_experiment() -> dict:
    docs = {
        "async_guide": "Python async coroutines use semaphore limits and timeouts for concurrency.",
        "sql_notes": "Hash join and nested loop join execute SQL relational queries.",
        "testing_doc": "Mutation testing and property shrinking improve unit test quality.",
        "nlp_doc": "TF-IDF ranking computes cosine similarity across sparse token vectors.",
        "perf_doc": "Benchmark p95 latency regression gates guard Python service speed.",
    }
    engine = TfidfSearchEngine(docs)
    hits = engine.search("python async semaphore", top_k=3)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"documents": len(docs), "query": "python async semaphore", "top_k": 3},
        metrics={
            "vocab_size": len(engine.idf),
            "top_doc": hits[0][0] if hits else None,
            "top_score": hits[0][1] if hits else 0.0,
            "matches_returned": len(hits),
        },
        observations=[
            f"Top match '{hits[0][0]}' scored cosine={hits[0][1]} against 5 indexed docs.",
            "Smoothed IDF prevented zero-weight collapse for rare or shared query terms.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
