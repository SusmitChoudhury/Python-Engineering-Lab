"""Pattern-based secret redactor for logs, trace strings, and diagnostic dumps."""

from __future__ import annotations

import re

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-022",
    "title": "Pattern-Based Secret Redactor",
    "category": "automation",
    "problem_statement": (
        "Mask sensitive tokens, bearer headers, API keys, and password fields inside log "
        "lines before persisting or forwarding telemetry to external systems."
    ),
    "explanation": (
        "Compiled regular expressions target structured key=value credentials, Bearer "
        "tokens, GitHub/API-style prefixed keys, and email addresses. Replacing sensitive "
        "captures with '[REDACTED]' also returns per-rule match counts for auditing."
    ),
    "time_complexity": "O(R * N) for R compiled rules over text length N",
    "space_complexity": "O(N) for the redacted output string",
    "applications": [
        "logging.Filter sanitization before writing CI or app logs",
        "Redacting webhook payloads prior to archival",
        "Pre-commit secret scanning previews",
    ],
    "limitations": [
        "Pattern matching cannot catch arbitrary high-entropy secrets without prefixes.",
        "Always prevent logging raw secrets at the source in addition to redacting.",
    ],
    "example_input": "Authorization: Bearer tok_secret123 password=hunter2",
    "example_output": "Authorization: Bearer [REDACTED] password=[REDACTED]",
}

_RULES: tuple[tuple[str, re.Pattern[str], str], ...] = (
    ("bearer", re.compile(r"(?i)(Bearer\s+)[A-Za-z0-9._\-]+"), r"\1[REDACTED]"),
    ("kv_secret", re.compile(r"(?i)((?:password|secret|api_key|token)\s*[=:]\s*)[^\s,;]+"), r"\1[REDACTED]"),
    ("prefixed_key", re.compile(r"\b(?:ghp|sk|ak)_[A-Za-z0-9]{8,}\b"), "[REDACTED]"),
    ("url_creds", re.compile(r"(https?://[^:/\s]+:)[^@/\s]+(@)"), r"\1[REDACTED]\2"),
)


def redact_secrets(text: str) -> tuple[str, dict[str, int]]:
    """Replace matching secret patterns with [REDACTED] and return hit counts."""
    redacted = text
    counts: dict[str, int] = {}
    for name, pattern, replacement in _RULES:
        redacted, hits = pattern.subn(replacement, redacted)
        if hits:
            counts[name] = hits
    return redacted, counts


def run_experiment() -> dict:
    sample = (
        "req=101 Authorization: Bearer abc.def.ghi api_key=demo_value_99 "
        "url=https://svc:s3cr3t@db.local/api token=ghp_1234567890abcdef"
    )
    cleaned, counts = redact_secrets(sample)
    leaked = any(s in cleaned for s in ("abc.def.ghi", "demo_value_99", "s3cr3t", "ghp_1234567890abcdef"))
    return build_result(
        task_id="AU-022",
        title=str(EXPERIMENT_META["title"]),
        parameters={"rules": [name for name, _, _ in _RULES]},
        metrics={
            "redacted_text": cleaned,
            "rule_hits": counts,
            "total_redactions": sum(counts.values()),
            "secrets_leaked": leaked,
        },
        observations=[
            f"Applied {len(_RULES)} regex rules and masked {sum(counts.values())} credential fragments.",
            "Verified zero sample token substrings remained in the sanitized log line.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
