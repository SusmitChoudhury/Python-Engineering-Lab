"""BM25 Okapi probabilistic document ranking engine."""

from __future__ import annotations

import math
import re
from collections import Counter

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-004",
    "title": "BM25 Ranking",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Score and rank a collection of documents for a keyword query using BM25 Okapi "
        "term-frequency saturation (k1) and document-length normalization (b)."
    ),
    "explanation": (
        "Unlike raw TF-IDF, BM25 saturates repeated term occurrences asymptotically via "
        "k1 and scales by document length relative to corpus average via b, preventing "
        "keyword-stuffed long documents from dominating short precise matches."
    ),
    "time_complexity": "O(N * L) indexing, O(N * |Q|) scoring",
    "space_complexity": "O(total unique doc terms)",
    "applications": [
        "Full-text search ranking in documentation sites and SQLite FTS",
        "Sparse lexical retriever in hybrid RAG pipelines",
        "Comparing length-normalization sensitivity on variable-length corpora",
    ],
    "limitations": [
        "Cannot bridge vocabulary mismatch without stemming or semantic vectors.",
        "Default k1=1.5, b=0.75 may require tuning for titles vs long articles.",
    ],
    "example_input": "4 docs including keyword-stuffed long doc vs concise match",
    "example_output": "Top-ranked BM25 document IDs and saturation scores",
}

_TOKEN_RE = re.compile(r"[a-z0-9]+")


class BM25Index:
    """In-memory BM25 Okapi document scorer."""

    def __init__(self, documents: dict[str, str], *, k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self.doc_tf: dict[str, Counter[str]] = {}
        self.doc_len: dict[str, int] = {}
        self.df: Counter[str] = Counter()
        for doc_id, text in documents.items():
            toks = _TOKEN_RE.findall(text.lower())
            self.doc_len[doc_id] = len(toks)
            counts = Counter(toks)
            self.doc_tf[doc_id] = counts
            for term in counts:
                self.df[term] += 1
        self.n_docs = len(documents)
        self.avgdl = (sum(self.doc_len.values()) / self.n_docs) if self.n_docs else 1.0

    def _idf(self, term: str) -> float:
        freq = self.df.get(term, 0)
        return math.log(1.0 + (self.n_docs - freq + 0.5) / (freq + 0.5))

    def score(self, query: str) -> list[tuple[str, float]]:
        q_terms = _TOKEN_RE.findall(query.lower())
        results: list[tuple[str, float]] = []
        for doc_id, tf_map in self.doc_tf.items():
            dl = self.doc_len[doc_id]
            norm = 1.0 - self.b + self.b * (dl / self.avgdl)
            total = 0.0
            for term in q_terms:
                tf = tf_map.get(term, 0)
                if tf == 0:
                    continue
                total += self._idf(term) * ((tf * (self.k1 + 1.0)) / (tf + self.k1 * norm))
            if total > 0:
                results.append((doc_id, round(total, 4)))
        results.sort(key=lambda pair: (-pair[1], pair[0]))
        return results


def run_experiment() -> dict:
    docs = {
        "concise": "btree index speeds database range queries",
        "stuffed": "index index index random filler words unrelated notes padding text extra noise",
        "other": "neural embeddings capture semantic text meaning",
        "hybrid": "database storage uses btree index and buffer pool pages",
    }
    bm25 = BM25Index(docs, k1=1.5, b=0.75)
    ranked = bm25.score("btree database index")
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"documents": len(docs), "k1": 1.5, "b": 0.75},
        metrics={
            "avg_doc_length": round(bm25.avgdl, 2),
            "top_doc": ranked[0][0],
            "top_score": ranked[0][1],
            "stuffed_score": dict(ranked).get("stuffed", 0.0),
        },
        observations=[
            f"BM25 ranked '{ranked[0][0]}' first ({ranked[0][1]}) above keyword-stuffed doc ({dict(ranked).get('stuffed', 0.0)}).",
            "Length normalization and k1 saturation jointly penalized filler-heavy repetition.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
