"""Regex and Shannon entropy hardcoded secret leak scanner."""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-017",
    "title": "Secret Leak Scanner",
    "category": "security_cryptography",
    "problem_statement": (
        "Scan source text or config snippets for accidentally committed secrets using "
        "known credential prefix regexes plus Shannon entropy screening on quoted literals."
    ),
    "explanation": (
        "Two complementary detectors run line-by-line: targeted regex patterns catch "
        "structured tokens (AWS access keys, PEM headers, generic ghp_/sk_ tokens), while "
        "entropy analysis flags long high-entropy literals (>=20 chars, >=3.8 bits/char)."
    ),
    "time_complexity": "O(n) over scanned text length",
    "space_complexity": "O(f) for f discovered redacted findings",
    "applications": [
        "Pre-commit and CI secret-scanning gates",
        "Log scrubbing before export",
        "Repository hygiene audits",
    ],
    "limitations": [
        "High-entropy checks can raise false positives on SHA digests or UUID fixtures.",
        "Redacts matched substrings in output to avoid leaking secrets into logs.",
    ],
    "example_input": "text containing synthetic AWS-style key and high-entropy token",
    "example_output": "findings list with rule name, line number, and redacted preview",
}

SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("aws_access_key_like", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("pem_private_key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("github_token_like", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
)
LITERAL_RE = re.compile(r"""['"]([A-Za-z0-9+/=_-]{20,})['"]""")


def char_entropy(text: str) -> float:
    if not text:
        return 0.0
    counts = Counter(text)
    total = len(text)
    return -sum((c / total) * math.log2(c / total) for c in counts.values())


def _redact(secret: str) -> str:
    return f"{secret[:4]}...({len(secret)} chars)" if len(secret) > 8 else "***"


def scan_text_for_secrets(text: str, *, entropy_threshold: float = 3.8) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        matched_spans: set[tuple[int, int]] = set()
        for rule, pattern in SECRET_PATTERNS:
            for match in pattern.finditer(line):
                matched_spans.add(match.span())
                findings.append(
                    {"line": lineno, "rule": rule, "preview": _redact(match.group(0))}
                )
        for match in LITERAL_RE.finditer(line):
            token = match.group(1)
            if any(s <= match.start(1) and match.end(1) <= e for s, e in matched_spans):
                continue
            ent = char_entropy(token)
            if ent >= entropy_threshold:
                findings.append(
                    {
                        "line": lineno,
                        "rule": "high_entropy_literal",
                        "entropy": round(ent, 2),
                        "preview": _redact(token),
                    }
                )
    return findings


def run_experiment() -> dict[str, Any]:
    fake_aws = "AKIA" + "IOSFODNN7EXAMPLE"
    fake_gh = "ghp_" + "Ab9xK2mQ7rT4vW8zL1pN6yC3"
    fake_generic = "q8Z1mN4pR7tV9xB2kL5wH6yJ3cD0fG"
    sample = (
        f'AWS_KEY = "{fake_aws}"\n'
        'NORMAL_WORD = "this_is_a_regular_label_string"\n'
        f'TOKEN = "{fake_gh}"\n'
        f'API_SECRET = "{fake_generic}"\n'
    )
    findings = scan_text_for_secrets(sample)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"lines_scanned": 4, "entropy_threshold": 3.8},
        metrics={
            "finding_count": len(findings),
            "rules_triggered": [str(f["rule"]) for f in findings],
            "findings": findings,
        },
        observations=[
            "Structured prefix regexes caught synthetic AWS and GitHub-style tokens.",
            "Entropy screening caught the opaque random secret while skipping the normal label.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
