"""Suffix Array with Kasai LCP construction and binary-search pattern matching."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DS-026",
    "title": "Suffix Array & LCP Index",
    "category": "data_structures",
    "problem_statement": (
        "Index a fixed text once so arbitrary substring queries and longest repeated substring "
        "discovery run without scanning the entire text on each request."
    ),
    "explanation": (
        "Prefix-doubling sorts all n suffixes in O(n log^2 n) (or O(n log n) with radix pass) "
        "using rank pairs. Kasai's algorithm then computes the Longest Common Prefix (LCP) "
        "between adjacent sorted suffixes in O(n). Substring queries binary search the array."
    ),
    "time_complexity": "build O(n log^2 n), Kasai LCP O(n), pattern search O(m log n)",
    "space_complexity": "O(n) integer arrays",
    "applications": [
        "Bioinformatics genome substring indexing",
        "Full-text search and distinct-substring counting",
        "Repeated-phrase detection and Burrows-Wheeler transforms",
    ],
    "limitations": [
        "Static index: modifying the underlying text requires rebuilding.",
        "Comparison-based Python sort adds a log n factor over SA-IS linear builders.",
    ],
    "example_input": "text='banana'; search('ana')",
    "example_output": "sa=[5,3,1,0,4,2], matches=[1,3], longest_repeat='ana'",
}


def build_suffix_array(text: str) -> list[int]:
    n = len(text)
    if n == 0:
        return []
    sa = list(range(n))
    rank = [ord(ch) for ch in text]
    tmp = [0] * n
    k = 1
    while k < n:
        sa.sort(key=lambda i: (rank[i], rank[i + k] if i + k < n else -1))
        tmp[sa[0]] = 0
        for idx in range(1, n):
            prev, curr = sa[idx - 1], sa[idx]
            prev_pair = (rank[prev], rank[prev + k] if prev + k < n else -1)
            curr_pair = (rank[curr], rank[curr + k] if curr + k < n else -1)
            tmp[curr] = tmp[prev] + (curr_pair != prev_pair)
        rank, tmp = tmp, rank
        if rank[sa[-1]] == n - 1:
            break
        k <<= 1
    return sa


def build_lcp_array(text: str, sa: list[int]) -> list[int]:
    n = len(text)
    if n == 0:
        return []
    inv = [0] * n
    for pos, start in enumerate(sa):
        inv[start] = pos
    lcp = [0] * n
    matched = 0
    for i in range(n):
        pos = inv[i]
        if pos == 0:
            continue
        j = sa[pos - 1]
        while i + matched < n and j + matched < n and text[i + matched] == text[j + matched]:
            matched += 1
        lcp[pos] = matched
        if matched:
            matched -= 1
    return lcp


class SuffixArrayIndex:
    """Immutable suffix array + LCP index over a single string."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.sa = build_suffix_array(text)
        self.lcp = build_lcp_array(text, self.sa)

    def search(self, pattern: str) -> list[int]:
        if not pattern:
            return []
        n, m = len(self.text), len(pattern)
        lo, hi = 0, n
        while lo < hi:
            mid = (lo + hi) // 2
            if self.text[self.sa[mid] : self.sa[mid] + m] < pattern:
                lo = mid + 1
            else:
                hi = mid
        start = lo
        hi = n
        while lo < hi:
            mid = (lo + hi) // 2
            if self.text[self.sa[mid] : self.sa[mid] + m] <= pattern:
                lo = mid + 1
            else:
                hi = mid
        return sorted(self.sa[start:lo])

    def longest_repeated_substring(self) -> str:
        if not self.lcp:
            return ""
        best_len = max(self.lcp)
        if best_len == 0:
            return ""
        pos = self.lcp.index(best_len)
        start = self.sa[pos]
        return self.text[start : start + best_len]


def run_experiment() -> dict:
    text = "banana"
    idx = SuffixArrayIndex(text)
    return build_result(
        task_id="DS-026",
        title=str(EXPERIMENT_META["title"]),
        parameters={"text": text, "pattern": "ana"},
        metrics={
            "suffix_array": idx.sa,
            "lcp_array": idx.lcp,
            "matches_ana": idx.search("ana"),
            "longest_repeated": idx.longest_repeated_substring(),
        },
        observations=[
            "Binary search on sorted suffixes found overlapping occurrences [1, 3] of 'ana'.",
            "Maximum LCP entry directly identified the longest repeated substring 'ana'.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
