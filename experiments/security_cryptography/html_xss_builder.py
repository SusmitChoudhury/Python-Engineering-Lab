"""Context-safe HTML escaper and allowlisted tag/attribute builder."""

from __future__ import annotations

import html
import re
from typing import Any
from urllib.parse import urlsplit

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-015",
    "title": "Context-Safe HTML XSS Builder",
    "category": "security_cryptography",
    "problem_statement": (
        "Construct safe HTML elements from untrusted text and URLs by escaping HTML "
        "entities, restricting tag and attribute names to allowlists, and rejecting "
        "dangerous URI schemes such as javascript: or data:."
    ),
    "explanation": (
        "Uses html.escape(quote=True) for both text nodes and double-quoted attribute values. "
        "URL attributes (href/src) are parsed via urlsplit and allowed only for http, https, "
        "mailto, or relative paths without schemes. Inline event handlers (on*) are blocked."
    ),
    "time_complexity": "O(n) over text and attribute length",
    "space_complexity": "O(n) rendered markup string",
    "applications": [
        "Server-side HTML email and report generation",
        "Preventing reflected and stored XSS in micro-templates",
        "Sanitizing user-supplied links and labels",
    ],
    "limitations": [
        "Does not parse or sanitize arbitrary raw HTML fragments or inline CSS style values.",
        "Production web apps should pair escaping with a strict Content-Security-Policy header.",
    ],
    "example_input": "build_element('a', {'href': 'javascript:alert(1)'}, '<script>')",
    "example_output": "raises ValueError on javascript: scheme; escapes text safely",
}

ALLOWED_TAGS = {"div", "span", "p", "a", "strong", "em", "code", "li", "ul"}
ALLOWED_ATTRS = {"href", "title", "class", "id", "rel"}
SAFE_SCHEMES = {"", "http", "https", "mailto"}
TAG_NAME_RE = re.compile(r"^[a-z0-9]+$")


def escape_text(value: str) -> str:
    return html.escape(value, quote=True)


def validate_url(url: str) -> str:
    cleaned = "".join(ch for ch in url.strip() if ord(ch) >= 32)
    scheme = urlsplit(cleaned).scheme.lower()
    if scheme not in SAFE_SCHEMES:
        raise ValueError(f"Disallowed URL scheme: {scheme!r}")
    return cleaned


def build_element(tag: str, text: str, attrs: dict[str, str] | None = None) -> str:
    name = tag.lower().strip()
    if name not in ALLOWED_TAGS or not TAG_NAME_RE.match(name):
        raise ValueError(f"Disallowed HTML tag: {tag!r}")
    parts: list[str] = []
    for attr_name, raw_val in sorted((attrs or {}).items()):
        key = attr_name.lower().strip()
        if key.startswith("on") or key not in ALLOWED_ATTRS:
            raise ValueError(f"Disallowed HTML attribute: {attr_name!r}")
        val = validate_url(raw_val) if key == "href" else raw_val
        parts.append(f'{key}="{escape_text(val)}"')
    attr_str = (" " + " ".join(parts)) if parts else ""
    return f"<{name}{attr_str}>{escape_text(text)}</{name}>"


def run_experiment() -> dict[str, Any]:
    safe_link = build_element(
        "a",
        'Click <script>alert("x")</script>',
        {"href": "https://example.org/docs?a=1&b=2", "rel": "noopener"},
    )
    js_blocked = False
    try:
        build_element("a", "bad", {"href": "javascript:alert(1)"})
    except ValueError:
        js_blocked = True
    onerror_blocked = False
    try:
        build_element("div", "bad", {"onerror": "alert(1)"})
    except ValueError:
        onerror_blocked = True
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"allowed_tags": sorted(ALLOWED_TAGS)},
        metrics={
            "rendered_link": safe_link,
            "script_tag_escaped": "&lt;script&gt;" in safe_link,
            "javascript_scheme_blocked": js_blocked,
            "inline_handler_blocked": onerror_blocked,
        },
        observations=[
            "Untrusted script markup and ampersands were entity-escaped safely.",
            "Both javascript: URIs and inline onerror attributes were rejected before rendering.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
