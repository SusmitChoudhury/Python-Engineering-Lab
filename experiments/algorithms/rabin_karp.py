"""Rabin-Karp rolling-hash substring matcher with exact verification on hash hits."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-011",
    "title": "Rabin-Karp Rolling Hash Search",
    "category": "algorithms",
    "problem_statement": (
        "Match substrings efficiently by updating window fingerprints in O(1) per shift "
        "rather than re-comparing all m characters at every position."
    ),
    "explanation": (
        "A polynomial rolling hash modulo a large prime evaluates each m-character window by "
        "subtracting the exiting character multiplied by base^(m-1), shifting by base, and "
        "adding the entering character. Exact slice equality verifies every hash collision."
    ),
    "time_complexity": "O(n + m) expected; O(n * m) worst case under adversarial collisions",
    "space_complexity": "O(1) auxiliary beyond match list",
    "applications": [
        "Plagiarism and near-duplicate document chunking",
        "Multi-pattern search of uniform length",
        "Content-defined rolling checksums (rsync family)",
    ],
    "limitations": [
        "Single fixed modulus risks collisions if inputs are crafted adversarially.",
        "Slower constant factor in CPython than str.find for single small patterns.",
    ],
    "example_input": "text='abracadabra', pattern='abra'",
    "example_output": "matches=[0, 7]",
}


def rabin_karp_search(
    text: str,
    pattern: str,
    base: int = 256,
    mod: int = 1_000_000_007,
) -> list[int]:
    n, m = len(text), len(pattern)
    if m == 0 or m > n:
        return []
    high_pow = pow(base, m - 1, mod)
    pat_hash = 0
    win_hash = 0
    for i in range(m):
        pat_hash = (pat_hash * base + ord(pattern[i])) % mod
        win_hash = (win_hash * base + ord(text[i])) % mod

    matches: list[int] = []
    for i in range(n - m + 1):
        if win_hash == pat_hash and text[i : i + m] == pattern:
            matches.append(i)
        if i < n - m:
            lead = (ord(text[i]) * high_pow) % mod
            win_hash = ((win_hash - lead) * base + ord(text[i + m])) % mod
    return matches


def run_experiment() -> dict:
    text = "abracadabra abracadabra"
    pattern = "abra"
    matches = rabin_karp_search(text, pattern)
    return build_result(
        task_id="AL-011",
        title=str(EXPERIMENT_META["title"]),
        parameters={"text_len": len(text), "pattern": pattern, "mod": 1_000_000_007},
        metrics={"matches": matches, "match_count": len(matches)},
        observations=[
            "Rolling polynomial update shifted the window hash in O(1) modular arithmetic.",
            "Direct slice comparison on hash equality guaranteed zero false positives.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
