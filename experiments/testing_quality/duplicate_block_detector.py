"""Rolling token-hash duplicate code block (Type-2 clone) detector."""

from __future__ import annotations

import hashlib
import io
import tokenize

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-014",
    "title": "Duplicate Block Detector",
    "category": "testing_quality",
    "problem_statement": (
        "Detect repeated token windows across Python source code while ignoring "
        "comments, whitespace, and optionally identifier names."
    ),
    "explanation": (
        "String-line matching misses reformatted or renamed copy-paste clones. Tokenizing "
        "via stdlib tokenize and hashing sliding windows of k normalized tokens locates "
        "structurally identical blocks in linear time."
    ),
    "time_complexity": "O(T) for T tokens and fixed window k",
    "space_complexity": "O(T) hash table of window occurrences",
    "applications": [
        "Spotting copy-pasted validation blocks ready for helper extraction",
        "Preventing silent divergence between parallel code paths",
        "Lightweight clone audit across small packages",
    ],
    "limitations": [
        "Fixed window size k misses slightly edited blocks with inserted lines.",
        "Identifier normalization can match coincidental boilerplate idioms.",
    ],
    "example_input": "Two functions with renamed variables sharing identical loop logic",
    "example_output": "Duplicate clone window count, line spans, and duplication ratio",
}


def tokenize_normalized(source: str, *, normalize_names: bool = True) -> list[tuple[str, int]]:
    """Convert Python source into (normalized_token, line_no) pairs."""
    skip = {
        tokenize.NL,
        tokenize.NEWLINE,
        tokenize.INDENT,
        tokenize.DEDENT,
        tokenize.COMMENT,
        tokenize.ENCODING,
        tokenize.ENDMARKER,
    }
    tokens: list[tuple[str, int]] = []
    reader = io.StringIO(source).readline
    for tok in tokenize.generate_tokens(reader):
        if tok.type in skip:
            continue
        if normalize_names and tok.type == tokenize.NAME and tok.string not in {
            "def", "return", "for", "in", "if", "else", "elif", "while", "and", "or", "not", "True", "False", "None"
        }:
            label = "ID"
        elif normalize_names and tok.type == tokenize.NUMBER:
            label = "NUM"
        else:
            label = tok.string
        tokens.append((label, tok.start[0]))
    return tokens


def find_duplicate_blocks(
    source: str,
    *,
    window: int = 12,
    normalize_names: bool = True,
) -> list[dict[str, object]]:
    """Return duplicate token windows with their starting line numbers."""
    toks = tokenize_normalized(source, normalize_names=normalize_names)
    if len(toks) < window:
        return []
    buckets: dict[str, list[int]] = {}
    for idx in range(len(toks) - window + 1):
        sig = " ".join(tok[0] for tok in toks[idx : idx + window])
        digest = hashlib.blake2b(sig.encode("utf-8"), digest_size=8).hexdigest()
        buckets.setdefault(digest, []).append(toks[idx][1])
    clones = [
        {"digest": digest, "lines": lines, "count": len(lines)}
        for digest, lines in buckets.items()
        if len(lines) > 1
    ]
    return clones


def run_experiment() -> dict:
    sample = (
        "def total_orders(orders):\n"
        "    acc = 0\n"
        "    for order in orders:\n"
        "        if order > 0:\n"
        "            acc = acc + order\n"
        "    return acc\n\n"
        "def total_refunds(refunds):\n"
        "    sum_val = 0\n"
        "    for ref in refunds:\n"
        "        if ref > 0:\n"
        "            sum_val = sum_val + ref\n"
        "    return sum_val\n"
    )
    clones = find_duplicate_blocks(sample, window=14, normalize_names=True)
    exact_clones = find_duplicate_blocks(sample, window=14, normalize_names=False)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"window_tokens": 14, "normalize_names": True},
        metrics={
            "normalized_clone_windows": len(clones),
            "exact_clone_windows": len(exact_clones),
        },
        observations=[
            f"Normalized token hashing caught {len(clones)} renamed clone windows vs {len(exact_clones)} exact.",
            "Identifier abstraction detects Type-2 clones missed by literal text diffs.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
