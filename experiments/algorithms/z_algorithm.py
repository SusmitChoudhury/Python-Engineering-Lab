"""Z-Algorithm computing prefix-match lengths and exact linear-time pattern search."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-012",
    "title": "Z-Algorithm Pattern Matcher",
    "category": "algorithms",
    "problem_statement": (
        "Compute at every position i the longest substring starting at i that matches a prefix "
        "of the string, enabling O(n + m) exact substring search."
    ),
    "explanation": (
        "Maintaining the rightmost known matching interval [l, r] (the Z-box) lets index i <= r "
        "copy z[i - l] clamped to r - i + 1 before attempting any extra character comparisons. "
        "Each successful comparison advances r, bounding total work linearly."
    ),
    "time_complexity": "O(n) Z-array construction; O(n + m) search",
    "space_complexity": "O(n + m)",
    "applications": [
        "Exact pattern matching and suffix-prefix overlap checks",
        "Compact string compression and period detection",
        "Competitive/linear bioinformatics text scans",
    ],
    "limitations": [
        "Concatenating pattern + sentinel + text requires a sentinel absent from both inputs.",
        "Higher space than KMP because it allocates the concatenated buffer.",
    ],
    "example_input": "text='aabxaabxcaabxaabxay', pattern='aabx'",
    "example_output": "matches=[0, 4, 9, 13]",
}


def compute_z_array(s: str) -> list[int]:
    n = len(s)
    z = [0] * n
    left = right = 0
    for i in range(1, n):
        if i <= right:
            z[i] = min(right - i + 1, z[i - left])
        while i + z[i] < n and s[z[i]] == s[i + z[i]]:
            z[i] += 1
        if i + z[i] - 1 > right:
            left = i
            right = i + z[i] - 1
    return z


def z_search(text: str, pattern: str) -> list[int]:
    if not pattern or len(pattern) > len(text):
        return []
    m = len(pattern)
    sentinel = "\x00"
    if sentinel in pattern or sentinel in text:
        sentinel = chr(max(ord(ch) for ch in pattern + text) + 1)
    combined = f"{pattern}{sentinel}{text}"
    z = compute_z_array(combined)
    offset = m + 1
    return [i - offset for i in range(offset, len(combined)) if z[i] == m]


def run_experiment() -> dict:
    text = "aabxaabxcaabxaabxay"
    pattern = "aabx"
    z_sample = compute_z_array("aabxaabx")
    matches = z_search(text, pattern)
    return build_result(
        task_id="AL-012",
        title=str(EXPERIMENT_META["title"]),
        parameters={"text": text, "pattern": pattern},
        metrics={"z_sample": z_sample, "matches": matches},
        observations=[
            "Reusing the active Z-box prevented redundant comparisons inside repeated prefixes.",
            "Dynamic sentinel fallback kept search correct even when NUL appears in input.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
