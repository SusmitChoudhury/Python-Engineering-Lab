"""Inverted index supporting boolean AND, OR, and NOT queries over postings sets."""

from __future__ import annotations

import re

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-005",
    "title": "Inverted Index",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Map normalized vocabulary terms to document ID posting sets and evaluate "
        "boolean query expressions combining AND, OR, and NOT operators."
    ),
    "explanation": (
        "Scanning every document linearly scales poorly for search. An inverted index "
        "precomputes term -> {doc_ids}, reducing exact boolean filters to fast set "
        "intersections, unions, and complements against the full universe of documents."
    ),
    "time_complexity": "O(total tokens) build, O(posting set sizes) query",
    "space_complexity": "O(sum unique terms per document)",
    "applications": [
        "Fast exact-keyword filtering in log viewers and code search",
        "Pre-filtering metadata tags before ranked scoring",
        "Teaching foundational search-engine indexing structures",
    ],
    "limitations": [
        "No phrase positions or proximity scoring in basic posting sets.",
        "Simple query parser handles flat precedence (NOT > AND > OR) without parentheses.",
    ],
    "example_input": "5 docs queried with 'python AND async AND NOT legacy'",
    "example_output": "Sorted matching document IDs",
}

_TOKEN_RE = re.compile(r"[a-z0-9]+")


class InvertedIndex:
    """Boolean inverted index using Python sets for posting lists."""

    def __init__(self) -> None:
        self.postings: dict[str, set[str]] = {}
        self.all_docs: set[str] = set()

    def add(self, doc_id: str, text: str) -> None:
        self.all_docs.add(doc_id)
        for term in set(_TOKEN_RE.findall(text.lower())):
            self.postings.setdefault(term, set()).add(doc_id)

    def _term_docs(self, token: str) -> set[str]:
        return set(self.postings.get(token.lower(), set()))

    def query(self, expr: str) -> list[str]:
        """Evaluate boolean expression with precedence NOT > AND > OR."""
        or_groups = re.split(r"\bOR\b", expr.strip())
        result: set[str] = set()
        for group in or_groups:
            and_parts = re.split(r"\bAND\b", group.strip())
            group_set = set(self.all_docs)
            for raw_part in and_parts:
                part = raw_part.strip()
                if not part:
                    continue
                if part.startswith("NOT "):
                    term = part[4:].strip()
                    group_set -= self._term_docs(term)
                else:
                    group_set &= self._term_docs(part)
            result |= group_set
        return sorted(result)


def run_experiment() -> dict:
    idx = InvertedIndex()
    docs = {
        "d1": "python async coroutines fast io",
        "d2": "python async legacy callback wrapper",
        "d3": "rust systems async runtime",
        "d4": "python pandas dataframe analytics",
        "d5": "sql btree index storage engine",
    }
    for doc_id, body in docs.items():
        idx.add(doc_id, body)
    hits_and = idx.query("python AND async AND NOT legacy")
    hits_or = idx.query("rust OR sql")
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"documents": len(docs)},
        metrics={
            "term_count": len(idx.postings),
            "and_not_hits": hits_and,
            "or_hits": hits_or,
        },
        observations=[
            f"Query 'python AND async AND NOT legacy' matched {hits_and}.",
            f"Query 'rust OR sql' matched {hits_or} using posting-set union.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
