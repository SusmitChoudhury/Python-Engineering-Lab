"""Conventional Commits parser and Markdown changelog grouper."""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-031",
    "title": "Conventional Commits Changelog Builder",
    "category": "automation",
    "problem_statement": (
        "Parse git commit headers following the Conventional Commits 1.0 specification, "
        "detect breaking changes, and group entries into a release changelog automatically."
    ),
    "explanation": (
        "A compiled regex extracts commit type, optional scope, breaking '!' marker, "
        "and description. Grouping valid entries by type and listing breaking changes "
        "separately produces deterministic Markdown notes and suggests semver bump level."
    ),
    "time_complexity": "O(C) single pass over C commit subjects",
    "space_complexity": "O(C) grouped changelog records",
    "applications": [
        "Automated release-note generation in CI pipelines",
        "Semantic version bump calculation (major/minor/patch)",
        "Commit-message lint hooks enforcing repo conventions",
    ],
    "limitations": [
        "Inspects single-line subjects; multi-line 'BREAKING CHANGE:' footers need body parsing.",
        "Non-conforming commit subjects are recorded separately rather than dropped silently.",
    ],
    "example_input": "['feat(api): add batch endpoint', 'fix!: reject negative ids']",
    "example_output": "bump='major', grouped sections, breaking=['reject negative ids']",
}

_COMMIT_RE = re.compile(
    r"^(?P<type>[a-z]+)(?:\((?P<scope>[^)]+)\))?(?P<breaking>!)?:\s+(?P<desc>.+)$"
)


@dataclass(frozen=True, slots=True)
class ParsedCommit:
    commit_type: str
    scope: str | None
    breaking: bool
    description: str


def parse_commit(subject: str) -> ParsedCommit | None:
    """Parse a single Conventional Commit subject line, or return None if invalid."""
    match = _COMMIT_RE.match(subject.strip())
    if not match:
        return None
    return ParsedCommit(
        commit_type=match.group("type"),
        scope=match.group("scope"),
        breaking=bool(match.group("breaking")),
        description=match.group("desc"),
    )


def build_changelog(subjects: list[str]) -> dict[str, object]:
    """Group conventional commits, identify breaking changes, and recommend semver bump."""
    groups: dict[str, list[str]] = defaultdict(list)
    breaking: list[str] = []
    invalid: list[str] = []

    for raw in subjects:
        parsed = parse_commit(raw)
        if parsed is None:
            invalid.append(raw)
            continue
        entry = f"**{parsed.scope}**: {parsed.description}" if parsed.scope else parsed.description
        groups[parsed.commit_type].append(entry)
        if parsed.breaking:
            breaking.append(entry)

    if breaking:
        bump = "major"
    elif "feat" in groups:
        bump = "minor"
    elif "fix" in groups or "perf" in groups:
        bump = "patch"
    else:
        bump = "none"

    return {
        "recommended_bump": bump,
        "groups": dict(sorted(groups.items())),
        "breaking": breaking,
        "invalid": invalid,
    }


def run_experiment() -> dict:
    commits = [
        "feat(cli): add --dry-run flag",
        "fix(parser): handle empty header lines",
        "docs: update installation guide",
        "feat(api)!: drop legacy v1 endpoint",
        "wip random commit",
    ]
    changelog = build_changelog(commits)
    return build_result(
        task_id="AU-031",
        title=str(EXPERIMENT_META["title"]),
        parameters={"commit_count": len(commits)},
        metrics=changelog,
        observations=[
            "Grouped valid commits by type and highlighted the breaking API change under 'major'.",
            "Quarantined the non-conforming 'wip random commit' subject without crashing.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
