"""Knuth-Morris-Pratt (KMP) exact substring matching using the LPS prefix function."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-010",
    "title": "Knuth-Morris-Pratt (KMP) Search",
    "category": "algorithms",
    "problem_statement": (
        "Locate all occurrences of a pattern of length m inside a text of length n with strict "
        "worst-case O(n + m) time even under repetitive adversarial inputs."
    ),
    "explanation": (
        "KMP precomputes the Longest Proper Prefix-Suffix (LPS) table for the pattern. On a "
        "mismatch at index j, the pattern shifts forward by reusing lps[j - 1] matched chars "
        "so the text index never backtracks."
    ),
    "time_complexity": "preprocess O(m), search O(n), total O(n + m) worst case",
    "space_complexity": "O(m) for the LPS table",
    "applications": [
        "Streaming log/byte pattern scanning without backtracking",
        "DNA motif detection over repetitive genomes",
        "String periodicity detection (n % (n - lps[-1]) == 0)",
    ],
    "limitations": [
        "Single-pattern matcher; Aho-Corasick is preferred for many simultaneous patterns.",
        "No wildcard or regex support.",
    ],
    "example_input": "text='ababcabcabababd', pattern='ababd'",
    "example_output": "lps=[0,0,1,2,0], matches=[10]",
}


def compute_lps(pattern: str) -> list[int]:
    lps = [0] * len(pattern)
    length = 0
    i = 1
    while i < len(pattern):
        if pattern[i] == pattern[length]:
            length += 1
            lps[i] = length
            i += 1
        elif length > 0:
            length = lps[length - 1]
        else:
            lps[i] = 0
            i += 1
    return lps


def kmp_search(text: str, pattern: str) -> list[int]:
    if not pattern:
        return []
    if len(pattern) > len(text):
        return []
    lps = compute_lps(pattern)
    matches: list[int] = []
    i = j = 0
    while i < len(text):
        if text[i] == pattern[j]:
            i += 1
            j += 1
            if j == len(pattern):
                matches.append(i - j)
                j = lps[j - 1]
        elif j > 0:
            j = lps[j - 1]
        else:
            i += 1
    return matches


def run_experiment() -> dict:
    text = "ababcabcabababdababd"
    pattern = "ababd"
    lps = compute_lps(pattern)
    matches = kmp_search(text, pattern)
    overlap = kmp_search("aaaaaa", "aaa")
    return build_result(
        task_id="AL-010",
        title=str(EXPERIMENT_META["title"]),
        parameters={"text": text, "pattern": pattern},
        metrics={"lps": lps, "matches": matches, "overlapping_aaa": overlap},
        observations=[
            "Text index moved strictly forward across both mismatches and full matches.",
            "Resetting j = lps[j - 1] captured all overlapping matches in 'aaaaaa'.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
