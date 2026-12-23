"""Offline local Markdown relative link validator."""

from __future__ import annotations

import re
import tempfile
from pathlib import Path

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-014",
    "title": "Markdown Relative Link Checker",
    "category": "automation",
    "problem_statement": (
        "Detect broken relative file links inside documentation Markdown files offline, "
        "skipping external URLs, mailto links, and same-page heading anchors."
    ),
    "explanation": (
        "A compiled regex extracts inline [text](target) references, ignores schemes "
        "like http(s):// and fragments (#...), strips optional heading anchors, and "
        "verifies resolved targets stay within the docs root and exist on disk."
    ),
    "time_complexity": "O(S + L) for S total doc bytes and L extracted links",
    "space_complexity": "O(L) for checked link result entries",
    "applications": [
        "CI documentation checks preventing dead README links",
        "Pre-release static site link validation",
        "Repository refactoring safety audits after moving files",
    ],
    "limitations": [
        "Does not verify heading fragment slugs or remote HTTP links.",
        "Reference-style Markdown links ([text][id]) are not parsed.",
    ],
    "example_input": "docs/index.md linking to guide.md, missing.md, and https://example.com",
    "example_output": "checked=2 local links, broken=1 ('missing.md'), external_skipped=1",
}

_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


def check_markdown_links(root: Path) -> dict[str, object]:
    """Validate relative links across all *.md files under root."""
    resolved_root = root.resolve()
    broken: list[dict[str, str]] = []
    valid_count = 0
    skipped_external = 0

    for md_file in sorted(root.rglob("*.md")):
        content = md_file.read_text(encoding="utf-8")
        for target in _LINK_RE.findall(content):
            if target.startswith(("#", "http://", "https://", "mailto:")):
                skipped_external += 1
                continue
            path_part = target.split("#", 1)[0].split("?", 1)[0]
            if not path_part:
                skipped_external += 1
                continue
            candidate = (md_file.parent / path_part).resolve()
            rel_source = md_file.relative_to(root).as_posix()
            if not candidate.is_relative_to(resolved_root):
                broken.append({"source": rel_source, "target": target, "reason": "escapes_root"})
            elif not candidate.exists():
                broken.append({"source": rel_source, "target": target, "reason": "missing"})
            else:
                valid_count += 1

    return {
        "valid_links": valid_count,
        "skipped_external": skipped_external,
        "broken_links": broken,
    }


def run_experiment() -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "guide.md").write_text("# Guide\nSee [Index](index.md#top).\n", encoding="utf-8")
        (root / "index.md").write_text(
            "# Docs\n[Guide](guide.md) | [Missing](missing.md) | [Web](https://example.com)\n",
            encoding="utf-8",
        )
        report = check_markdown_links(root)
    return build_result(
        task_id="AU-014",
        title=str(EXPERIMENT_META["title"]),
        parameters={"files": ["guide.md", "index.md"]},
        metrics={**report, "broken_count": len(report["broken_links"])},
        observations=[
            "Relative links with heading fragments resolved cleanly against the parent directory.",
            "Broken target 'missing.md' was flagged while external HTTPS URLs were skipped offline.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
