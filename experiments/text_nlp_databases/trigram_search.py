"""Character trigram fuzzy search index using Jaccard similarity."""

from __future__ import annotations

from collections import defaultdict

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-029",
    "title": "Fuzzy Character Trigram Search Index",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Retrieve typo-tolerant string matches quickly from a vocabulary without scanning "
        "every entry with full edit distance."
    ),
    "explanation": (
        "Pads strings with boundary markers ('  text  ') and indexes overlapping 3-character "
        "slices in an inverted trigram dictionary. Querying collects candidate IDs sharing "
        "trigrams and ranks them by exact trigram Jaccard similarity."
    ),
    "time_complexity": "O(sum of posting lengths of query trigrams)",
    "space_complexity": "O(total trigrams across corpus)",
    "applications": [
        "PostgreSQL pg_trgm-style fuzzy identifier search",
        "Autocomplete tolerant of transposition typos",
        "Command and filename fuzzy pickers",
    ],
    "limitations": [
        "Very short queries (<3 chars) yield sparse trigrams even with boundary padding.",
        "Jaccard similarity alone does not reflect prefix preference.",
    ],
    "example_input": "Search 'algoritm' against 8 module names",
    "example_output": "top match = 'algorithms' with highest trigram Jaccard score",
}


def trigrams(text: str) -> set[str]:
    padded = f"  {text.lower().strip()}  "
    if len(padded) < 3:
        return {padded}
    return {padded[i : i + 3] for i in range(len(padded) - 2)}


class TrigramIndex:
    def __init__(self, items: list[str]) -> None:
        self.items = list(items)
        self.item_trigrams: list[set[str]] = []
        self.index: dict[str, set[int]] = defaultdict(set)
        for idx, item in enumerate(self.items):
            tgs = trigrams(item)
            self.item_trigrams.append(tgs)
            for tg in tgs:
                self.index[tg].add(idx)

    def search(self, query: str, *, top_k: int = 3) -> list[tuple[str, float]]:
        q_tgs = trigrams(query)
        candidates: set[int] = set()
        for tg in q_tgs:
            candidates.update(self.index.get(tg, ()))
        scored: list[tuple[str, float]] = []
        for idx in candidates:
            d_tgs = self.item_trigrams[idx]
            union = len(q_tgs | d_tgs)
            score = len(q_tgs & d_tgs) / union if union else 0.0
            scored.append((self.items[idx], round(score, 4)))
        scored.sort(key=lambda pair: (-pair[1], pair[0]))
        return scored[:top_k]


def run_experiment() -> dict:
    corpus = [
        "algorithms",
        "automation",
        "data_structures",
        "data_engineering",
        "ml_engineering",
        "python_internals",
        "security_cryptography",
        "systems_networking",
    ]
    idx = TrigramIndex(corpus)
    hits = idx.search("algoritm", top_k=3)

    return build_result(
        task_id="TN-029",
        title=str(EXPERIMENT_META["title"]),
        parameters={"corpus_size": len(corpus), "query": "algoritm"},
        metrics={
            "top_match": hits[0][0] if hits else None,
            "top_score": hits[0][1] if hits else 0.0,
            "candidates_returned": len(hits),
        },
        observations=[
            f"Typo query 'algoritm' matched '{hits[0][0]}' with Jaccard score {hits[0][1]}.",
            "Inverted trigram posting sets pruned unrelated corpus strings before scoring.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
