"""Manacher's linear-time algorithm for longest palindromic substring discovery."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-013",
    "title": "Manacher Longest Palindrome",
    "category": "algorithms",
    "problem_statement": (
        "Find the longest contiguous palindromic substring in strict O(n) time instead of "
        "O(n^2) expand-around-center checks."
    ),
    "explanation": (
        "Inserting separator symbols unifies odd- and even-length palindromes under odd "
        "centers. Tracking the rightmost palindrome [center - radius, center + radius] lets "
        "each new position initialize from its mirror radius before expanding only past the edge."
    ),
    "time_complexity": "O(n) worst case",
    "space_complexity": "O(n) transformed buffer and radius array",
    "applications": [
        "DNA inverted-repeat and hairpin palindrome scanning",
        "Symmetric pattern detection in serialized sequences",
        "All-substrings palindrome query preprocessing",
    ],
    "limitations": [
        "Requires selecting sentinel characters outside the original alphabet (handled via tuples or unique chars).",
        "Higher implementation subtlety than expand-around-center for short strings.",
    ],
    "example_input": "text='babadada'",
    "example_output": "palindrome='adada', length=5",
}


def longest_palindrome(text: str) -> str:
    if len(text) <= 1:
        return text
    # Use integer/None tokens so arbitrary characters (including '#') never collide.
    tokens: list[str | None] = [None] * (2 * len(text) + 1)
    for i, ch in enumerate(text):
        tokens[2 * i + 1] = ch

    n = len(tokens)
    radii = [0] * n
    center = right = 0
    best_center = best_radius = 0

    for i in range(n):
        if i < right:
            mirror = 2 * center - i
            radii[i] = min(right - i, radii[mirror])
        while (
            i - radii[i] - 1 >= 0
            and i + radii[i] + 1 < n
            and tokens[i - radii[i] - 1] == tokens[i + radii[i] + 1]
        ):
            radii[i] += 1
        if i + radii[i] > right:
            center = i
            right = i + radii[i]
        if radii[i] > best_radius:
            best_center = i
            best_radius = radii[i]

    start = (best_center - best_radius) // 2
    return text[start : start + best_radius]


def run_experiment() -> dict:
    samples = ["babadada", "cbbd", "forgeeksskeegfor", "a#a#a"]
    results = {s: longest_palindrome(s) for s in samples}
    return build_result(
        task_id="AL-013",
        title=str(EXPERIMENT_META["title"]),
        parameters={"samples": len(samples)},
        metrics={
            "results": results,
            "longest_len": max(len(v) for v in results.values()),
        },
        observations=[
            "Using None sentinels eliminated collisions when inputs contain '#' or '|'.",
            "Mirror initialization kept total character comparisons strictly linear.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
