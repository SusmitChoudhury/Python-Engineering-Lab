"""Shell metacharacter and argv allowlist command guard."""

from __future__ import annotations

import shlex
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-013",
    "title": "Command Injection Guard",
    "category": "security_cryptography",
    "problem_statement": (
        "Validate CLI command strings against shell metacharacters, command chaining, "
        "subshell substitutions, and an explicit executable allowlist before execution."
    ),
    "explanation": (
        "Inspects raw input for dangerous shell control tokens (;, |, &, `, $(, >, <, \\n), "
        "parses safely with shlex.split, checks that argv[0] is in an explicit allowlist, "
        "and returns sanitized argv tokens suitable for subprocess with shell=False."
    ),
    "time_complexity": "O(n) over command string length",
    "space_complexity": "O(n) parsed argv tokens",
    "applications": [
        "CI/CD runners accepting structured command configs",
        "Automated lab task validators",
        "Preventing subprocess shell=True vulnerabilities",
    ],
    "limitations": [
        "Does not inspect program-specific dangerous flags unless caller adds per-binary rules.",
        "Never replace shell=False with shell=True even after regex validation.",
    ],
    "example_input": "validate_command('pytest tests/ -q; rm -rf /', {'pytest'})",
    "example_output": "raises ValueError for shell metacharacter ';'",
}

FORBIDDEN_TOKENS = (";", "|", "&", "`", "$(", ">", "<", "\n", "\r", "\x00")


def validate_command(
    command: str,
    allowed_bins: set[str],
    *,
    blocked_flags: set[str] | None = None,
) -> list[str]:
    """Validate command string and return safe argv list for shell=False execution."""
    if not command.strip():
        raise ValueError("Empty command rejected")
    for token in FORBIDDEN_TOKENS:
        if token in command:
            raise ValueError(f"Forbidden shell metacharacter {token!r}")
    argv = shlex.split(command, posix=True)
    if not argv:
        raise ValueError("Command parsed to empty argv")
    binary = argv[0]
    if binary not in allowed_bins:
        raise ValueError(f"Executable {binary!r} is not in allowlist")
    if blocked_flags:
        for arg in argv[1:]:
            if arg in blocked_flags:
                raise ValueError(f"Blocked flag {arg!r}")
    return argv


def run_experiment() -> dict[str, Any]:
    allowed = {"pytest", "ruff", "git"}
    cases = [
        "pytest tests/unit -q",
        "pytest tests/ && id",
        "git status; cat /etc/passwd",
        "echo $(whoami)",
        "curl https://evil.example",
        "git log | head",
    ]
    results: dict[str, str] = {}
    blocked = 0
    for cmd in cases:
        try:
            argv = validate_command(cmd, allowed)
            results[cmd] = f"allowed:{argv[0]}"
        except ValueError:
            results[cmd] = "blocked"
            blocked += 1
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"allowlist": sorted(allowed), "case_count": len(cases)},
        metrics={"allowed_count": len(cases) - blocked, "blocked_count": blocked, "results": results},
        observations=[
            "Benign 'pytest tests/unit -q' parsed cleanly into an argv list.",
            "Chaining, subshell substitution, piping, and unapproved binaries were all blocked.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
