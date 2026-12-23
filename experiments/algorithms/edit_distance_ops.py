"""Levenshtein edit distance with explicit insert/delete/replace/match operation script."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-025",
    "title": "Edit Distance & Op Script Alignment",
    "category": "algorithms",
    "problem_statement": (
        "Measure minimum single-character edit distance between two strings and emit an "
        "executable edit script transforming the source string into the target."
    ),
    "explanation": (
        "Dynamic programming populates the (m + 1) x (n + 1) Levenshtein cost table across "
        "insert, delete, and substitute transitions. Backtracking from (m, n) to (0, 0) yields "
        "an ordered list of atomic operations that replays cleanly from source to target."
    ),
    "time_complexity": "O(m * n)",
    "space_complexity": "O(m * n) to retain traceback matrix",
    "applications": [
        "Spell-checking suggestions and fuzzy CLI matching",
        "Diff viewers and minimal patch generation",
        "Bioinformatics pairwise sequence alignment",
    ],
    "limitations": [
        "Quadratic time and space restrict very long strings without Myers diff or banded DP.",
        "Unit costs treat substitutions identically to single inserts/deletes.",
    ],
    "example_input": "src='kitten', dst='sitting'",
    "example_output": "distance=3, ops=[replace k->s, keep i..t, replace e->i, keep n, insert g]",
}


def edit_distance_with_ops(src: str, dst: str) -> tuple[int, list[tuple[str, str, str]]]:
    """Return (distance, ops) where each op is (kind, src_char, dst_char)."""
    m, n = len(src), len(dst)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        dp[i][0] = i
    for j in range(n + 1):
        dp[0][j] = j

    for i in range(1, m + 1):
        sc = src[i - 1]
        for j in range(1, n + 1):
            dc = dst[j - 1]
            if sc == dc:
                dp[i][j] = dp[i - 1][j - 1]
            else:
                dp[i][j] = 1 + min(dp[i - 1][j], dp[i][j - 1], dp[i - 1][j - 1])

    ops: list[tuple[str, str, str]] = []
    i, j = m, n
    while i > 0 or j > 0:
        if i > 0 and j > 0 and src[i - 1] == dst[j - 1] and dp[i][j] == dp[i - 1][j - 1]:
            ops.append(("match", src[i - 1], dst[j - 1]))
            i -= 1
            j -= 1
        elif i > 0 and j > 0 and dp[i][j] == dp[i - 1][j - 1] + 1:
            ops.append(("replace", src[i - 1], dst[j - 1]))
            i -= 1
            j -= 1
        elif i > 0 and dp[i][j] == dp[i - 1][j] + 1:
            ops.append(("delete", src[i - 1], ""))
            i -= 1
        else:
            ops.append(("insert", "", dst[j - 1]))
            j -= 1
    ops.reverse()
    return dp[m][n], ops


def apply_ops(ops: list[tuple[str, str, str]]) -> str:
    return "".join(dst_ch for kind, _, dst_ch in ops if kind != "delete")


def run_experiment() -> dict:
    src, dst = "kitten", "sitting"
    dist, ops = edit_distance_with_ops(src, dst)
    rebuilt = apply_ops(ops)
    non_match = sum(1 for kind, _, _ in ops if kind != "match")
    return build_result(
        task_id="AL-025",
        title=str(EXPERIMENT_META["title"]),
        parameters={"source": src, "target": dst},
        metrics={
            "distance": dist,
            "edit_ops_count": non_match,
            "rebuilt_matches_target": rebuilt == dst,
            "operations": [list(op) for op in ops],
        },
        observations=[
            "Replaying the backtracked operation script reproduced 'sitting' verbatim.",
            "Number of non-match edits exactly equaled the Levenshtein DP distance 3.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
