"""Minimal safe {{var}} template renderer with HTML escaping and strict missing-key checks."""

from __future__ import annotations

import html
import re
from collections.abc import Mapping

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-009",
    "title": "Safe Minimal Template Renderer",
    "category": "automation",
    "problem_statement": (
        "Render {{placeholder}} text templates from context dictionaries without eval() "
        "or arbitrary attribute traversal, escaping HTML-sensitive values by default."
    ),
    "explanation": (
        "A compiled regex matches strict identifier tokens inside double braces. "
        "Only explicit dictionary keys are resolved, HTML escaping neutralizes angle "
        "brackets and quotes, and missing keys raise KeyError when strict mode is enabled."
    ),
    "time_complexity": "O(N) single regex substitution pass over template length N",
    "space_complexity": "O(N) for rendered output string",
    "applications": [
        "Email and webhook notification body formatting",
        "Static report and release-note boilerplate generation",
        "Untrusted user-editable message templates",
    ],
    "limitations": [
        "Does not support loops, conditionals, or nested dotted expressions.",
        "Escaping is HTML-oriented; SQL or shell contexts require dedicated parameterization.",
    ],
    "example_input": "template='<p>Hi {{name}}</p>', context={'name': '<script>'}",
    "example_output": "'<p>Hi &lt;script&gt;</p>'",
}

_TOKEN_RE = re.compile(r"\{\{\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*\}\}")


def render_template(
    template: str,
    context: Mapping[str, object],
    *,
    escape_html: bool = True,
    strict: bool = True,
) -> str:
    """Substitute {{identifier}} placeholders safely from context."""

    def replace(match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in context:
            if strict:
                raise KeyError(f"missing template variable: {key}")
            return match.group(0)
        text = str(context[key])
        return html.escape(text, quote=True) if escape_html else text

    return _TOKEN_RE.sub(replace, template)


def extract_variables(template: str) -> list[str]:
    """Return sorted unique placeholder variable names found in template."""
    return sorted(set(_TOKEN_RE.findall(template)))


def run_experiment() -> dict:
    tmpl = "<div>Hello {{ user }}, build {{build_id}} status: {{ status }}</div>"
    rendered = render_template(
        tmpl,
        {"user": "<admin & ops>", "build_id": 142, "status": "ok"},
        escape_html=True,
    )
    missing_caught = False
    try:
        render_template(tmpl, {"user": "alice"}, strict=True)
    except KeyError:
        missing_caught = True
    return build_result(
        task_id="AU-009",
        title=str(EXPERIMENT_META["title"]),
        parameters={"template_vars": extract_variables(tmpl)},
        metrics={
            "rendered": rendered,
            "script_tag_escaped": "&lt;admin &amp; ops&gt;" in rendered,
            "missing_key_caught": missing_caught,
        },
        observations=[
            "HTML escaping neutralized '<', '>', and '&' inside substituted values.",
            "Strict rendering rejected templates with unresolved placeholder keys.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
