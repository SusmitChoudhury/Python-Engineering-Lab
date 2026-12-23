"""Markdown heading parser and GitHub-style anchor slug TOC generator."""

from __future__ import annotations

import re
from collections import Counter

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-030",
    "title": "Markdown Heading & Slug TOC Extractor",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Extract hierarchical Markdown Table of Contents links accurately while ignoring "
        "fenced code blocks and deduplicating repeated heading anchor slugs."
    ),
    "explanation": (
        "Tracks fenced code block state (``` / ~~~) so `# comments` inside shell snippets "
        "are skipped. Generates lowercase hyphenated anchor slugs and appends `-1`, `-2` "
        "suffixes on duplicate headings matching GitHub Markdown behavior."
    ),
    "time_complexity": "O(L) single scan over Markdown lines",
    "space_complexity": "O(H) extracted headings",
    "applications": [
        "Automated README Table of Contents generation",
        "Documentation anchor link validation",
        "Static site sidebar outline builders",
    ],
    "limitations": [
        "Handles ATX headings (# Title) rather than Setext underline headings.",
        "Assumes standard ASCII/Unicode word normalization for slugs.",
    ],
    "example_input": "Markdown doc with fenced bash # comments and duplicate 'Setup' headings",
    "example_output": "fenced comments ignored; slugs=['overview', 'setup', 'setup-1']",
}

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")


def slugify_heading(title: str, seen: Counter[str]) -> str:
    base = re.sub(r"[^\w\s-]", "", title.lower()).strip()
    base = re.sub(r"[\s_]+", "-", base)
    count = seen[base]
    seen[base] += 1
    return base if count == 0 else f"{base}-{count}"


def extract_toc(markdown: str) -> list[dict[str, object]]:
    in_fence = False
    seen: Counter[str] = Counter()
    headings: list[dict[str, object]] = []
    for raw in markdown.splitlines():
        stripped = raw.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = _HEADING_RE.match(stripped)
        if match:
            level = len(match.group(1))
            title = match.group(2).strip()
            headings.append({"level": level, "title": title, "slug": slugify_heading(title, seen)})
    return headings


def run_experiment() -> dict:
    doc = (
        "# Overview\n\nIntro text.\n\n```bash\n# shell comment not a heading\n```\n\n"
        "## Setup\n\nSteps.\n\n## Setup\n\nMore steps.\n"
    )
    toc = extract_toc(doc)

    return build_result(
        task_id="TN-030",
        title=str(EXPERIMENT_META["title"]),
        parameters={"lines": len(doc.splitlines())},
        metrics={
            "headings_extracted": len(toc),
            "slugs": [h["slug"] for h in toc],
            "ignored_code_comment": all("# shell" not in str(h["title"]) for h in toc),
        },
        observations=[
            "Fence tracking ignored '# shell comment' inside the bash code block.",
            "Duplicate heading 'Setup' received unique deduplicated anchor slug 'setup-1'.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
