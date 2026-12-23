"""Soundex and simplified Metaphone phonetic encoding algorithms."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-007",
    "title": "Phonetic Codes",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Encode English names and words into phonetic keys using American Soundex and "
        "a simplified Metaphone algorithm so homophones collide to identical codes."
    ),
    "explanation": (
        "Fuzzy name matching benefits from pronunciation keys rather than character edits "
        "alone. Soundex retains the leading letter and maps consonant groups to digits "
        "1-6 (padded to 4 chars), while Metaphone applies English digraph rules."
    ),
    "time_complexity": "O(L) per word of length L",
    "space_complexity": "O(L) for output code buffer",
    "applications": [
        "Customer record linkage and surname deduplication",
        "Fuzzy lookup in speech-transcribed proper nouns",
        "Phonetic indexing columns in relational databases",
    ],
    "limitations": [
        "Rules are tuned for English spelling and perform unevenly on other languages.",
        "Aggressive folding produces false-positive collisions on short names.",
    ],
    "example_input": "Name pairs ('Robert','Rupert'), ('Smith','Smyth'), ('Catherine','Katherine')",
    "example_output": "Soundex and simplified Metaphone codes with match rates",
}

_SOUNDEX_MAP = {
    **dict.fromkeys("BFPV", "1"),
    **dict.fromkeys("CGJKQSXZ", "2"),
    **dict.fromkeys("DT", "3"),
    "L": "4",
    **dict.fromkeys("MN", "5"),
    "R": "6",
}


def soundex(word: str) -> str:
    """Compute standard 4-character American Soundex code."""
    letters = [ch for ch in word.upper() if ch.isalpha()]
    if not letters:
        return "0000"
    first = letters[0]
    digits: list[str] = []
    prev_code = _SOUNDEX_MAP.get(first, "")
    for ch in letters[1:]:
        code = _SOUNDEX_MAP.get(ch, "")
        if code and code != prev_code:
            digits.append(code)
        prev_code = code if code else ("" if ch in "AEIOUY" else prev_code)
    return (first + "".join(digits) + "000")[:4]


def simple_metaphone(word: str, *, max_len: int = 5) -> str:
    """Compute a concise simplified Metaphone phonetic key."""
    s = "".join(ch for ch in word.upper() if ch.isalpha())
    if not s:
        return ""
    for prefix, repl in (("KN", "N"), ("GN", "N"), ("PN", "N"), ("WR", "R"), ("AE", "E")):
        if s.startswith(prefix):
            s = repl + s[2:]
    s = s.replace("PH", "F").replace("SH", "X").replace("CH", "X").replace("TH", "0")
    s = s.replace("CK", "K").replace("DG", "J").replace("Q", "K").replace("Z", "S")
    # Collapse adjacent duplicates
    dedup = [s[0]]
    for ch in s[1:]:
        if ch != dedup[-1]:
            dedup.append(ch)
    out = [dedup[0]]
    for idx, ch in enumerate(dedup[1:], start=1):
        if ch in "AEIOU":
            continue
        if ch == "C":
            nxt = dedup[idx + 1] if idx + 1 < len(dedup) else ""
            out.append("S" if nxt in "EIY" else "K")
        elif ch == "W" or ch == "Y":
            continue
        else:
            out.append(ch)
    return "".join(out)[:max_len]


def run_experiment() -> dict:
    pairs = [("Robert", "Rupert"), ("Smith", "Smyth"), ("Ashcraft", "Ashcroft"), ("Philip", "Fillip")]
    sx_matches = sum(1 for a, b in pairs if soundex(a) == soundex(b))
    mp_matches = sum(1 for a, b in pairs if simple_metaphone(a) == simple_metaphone(b))
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"pairs": len(pairs)},
        metrics={
            "soundex_matches": sx_matches,
            "metaphone_matches": mp_matches,
            "sample_codes": {a: {"soundex": soundex(a), "metaphone": simple_metaphone(a)} for a, _ in pairs},
        },
        observations=[
            f"Soundex matched {sx_matches}/{len(pairs)} homophone pairs; Metaphone matched {mp_matches}/{len(pairs)}.",
            "Silent-H and PH->F rules aligned Philip/Fillip cleanly under Metaphone.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
