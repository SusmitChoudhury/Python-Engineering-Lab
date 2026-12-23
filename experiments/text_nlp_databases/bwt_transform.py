"""Burrows-Wheeler Transform (BWT) with exact LF-mapping inverse."""

from __future__ import annotations

import itertools

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-018",
    "title": "BWT Transform",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Compute the reversible Burrows-Wheeler Transform of a string to cluster identical "
        "characters together, then invert it exactly using LF-mapping."
    ),
    "explanation": (
        "Sorting all cyclic rotations places characters sharing the same right context "
        "adjacent in the last column L, producing long runs ideal for MTF/RLE. Because "
        "identical characters maintain relative order between F (first) and L (last), "
        "LF-mapping reconstructs the original string without storing the rotation table."
    ),
    "time_complexity": "O(n^2 log n) direct rotation sort, O(n) LF-mapping inverse",
    "space_complexity": "O(n^2) naive rotation table (O(n) for inverse)",
    "applications": [
        "Core stage of bzip2 block-sorting compression",
        "FM-index compressed substring search in bioinformatics",
        "Increasing run-length compressibility on repetitive logs",
    ],
    "limitations": [
        "Naive rotation sort uses quadratic memory; production uses suffix arrays.",
        "Sentinel character must not appear in input alphabet (avoided via primary index).",
    ],
    "example_input": "String 'banana_bandana_bananas'",
    "example_output": "Transformed last column, primary index, run count drop, exact inverse",
}


def bwt_encode(text: str) -> tuple[str, int]:
    """Return (last_column, primary_index) for the Burrows-Wheeler Transform."""
    if not text:
        return "", 0
    n = len(text)
    order = sorted(range(n), key=lambda i: text[i:] + text[:i])
    last_col = "".join(text[(i - 1) % n] for i in order)
    primary = order.index(0)
    return last_col, primary


def bwt_decode(last_col: str, primary_index: int) -> str:
    """Invert BWT using O(n) LF-mapping rank array."""
    n = len(last_col)
    if n == 0:
        return ""
    first_col = "".join(sorted(last_col))
    # Map each occurrence in F to its starting position
    first_pos: dict[str, int] = {}
    for idx, ch in enumerate(first_col):
        first_pos.setdefault(ch, idx)
    # Build LF-mapping: index i in L -> corresponding index in F
    seen: dict[str, int] = {}
    lf = [0] * n
    for idx, ch in enumerate(last_col):
        occ = seen.get(ch, 0)
        lf[idx] = first_pos[ch] + occ
        seen[ch] = occ + 1

    out = [""] * n
    row = primary_index
    for pos in range(n - 1, -1, -1):
        out[pos] = last_col[row]
        row = lf[row]
    return "".join(out)


def _count_runs(text: str) -> int:
    return 0 if not text else 1 + sum(1 for a, b in itertools.pairwise(text) if a != b)


def run_experiment() -> dict:
    sample = "banana_bandana_bananas_abracadabra"
    transformed, primary = bwt_encode(sample)
    restored = bwt_decode(transformed, primary)
    runs_before = _count_runs(sample)
    runs_after = _count_runs(transformed)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"input_length": len(sample)},
        metrics={
            "primary_index": primary,
            "runs_before": runs_before,
            "runs_after": runs_after,
            "lossless": restored == sample,
            "transformed_preview": transformed[:16],
        },
        observations=[
            f"BWT reduced character runs from {runs_before} to {runs_after} without dropping data.",
            "LF-mapping reconstructed the exact original string using only L and primary_index.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
