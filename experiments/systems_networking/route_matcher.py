"""HTTP path template router with parameter capture and wildcard matching."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-009",
    "title": "HTTP Route Matcher",
    "category": "systems_networking",
    "problem_statement": (
        "Match incoming HTTP method and URL paths against route templates supporting static "
        "segments, named {param} captures, and trailing *path wildcards with deterministic precedence."
    ),
    "explanation": (
        "Routes are stored in a segment trie where static edges take priority over parameter "
        "edges, which take priority over catch-all wildcards. Matching returns the handler "
        "name and captured parameter dictionary, or distinguishes 404 from 405 method mismatch."
    ),
    "time_complexity": "O(s) per lookup for s URL path segments",
    "space_complexity": "O(total registered template segments)",
    "applications": [
        "Lightweight web frameworks and API gateways",
        "Mock HTTP server dispatching",
        "URL policy and rate-limit bucket classification",
    ],
    "limitations": [
        "Does not support inline regex constraints inside parameter tokens.",
        "Assumes query strings are already stripped before matching.",
    ],
    "example_input": "GET /users/42/posts/hello-world",
    "example_output": "handler='get_post', params={'user_id': '42', 'slug': 'hello-world'}",
}


@dataclass
class _TrieNode:
    static: dict[str, _TrieNode]
    param_name: str | None = None
    param_child: _TrieNode | None = None
    wildcard_name: str | None = None
    handlers: dict[str, str] | None = None
    wildcard_handlers: dict[str, str] | None = None


def _new_node() -> _TrieNode:
    return _TrieNode(static={}, handlers={}, wildcard_handlers={})


def _split_path(path: str) -> list[str]:
    stripped = path.strip("/")
    return [] if not stripped else stripped.split("/")


class RouteMatcher:
    """Segment trie HTTP router with static > param > wildcard precedence."""

    def __init__(self) -> None:
        self._root = _new_node()

    def add_route(self, method: str, template: str, handler: str) -> None:
        node = self._root
        segments = _split_path(template)
        method_key = method.upper()
        for idx, seg in enumerate(segments):
            if seg.startswith("*"):
                if idx != len(segments) - 1:
                    raise ValueError("Wildcard segment must be last")
                node.wildcard_name = seg[1:] or "path"
                assert node.wildcard_handlers is not None
                node.wildcard_handlers[method_key] = handler
                return
            if seg.startswith("{") and seg.endswith("}"):
                name = seg[1:-1]
                if node.param_child is None:
                    node.param_name = name
                    node.param_child = _new_node()
                node = node.param_child
            else:
                node = node.static.setdefault(seg, _new_node())
        assert node.handlers is not None
        node.handlers[method_key] = handler

    def match(self, method: str, path: str) -> tuple[int, str | None, dict[str, str]]:
        """Return (status_code, handler_name, params) where status is 200, 404, or 405."""
        segments = _split_path(path)
        node = self._root
        params: dict[str, str] = {}
        method_key = method.upper()

        for idx, seg in enumerate(segments):
            if seg in node.static:
                node = node.static[seg]
            elif node.param_child is not None and node.param_name is not None:
                params[node.param_name] = seg
                node = node.param_child
            elif node.wildcard_name is not None and node.wildcard_handlers:
                params[node.wildcard_name] = "/".join(segments[idx:])
                if method_key in node.wildcard_handlers:
                    return (200, node.wildcard_handlers[method_key], params)
                return (405, None, {})
            else:
                return (404, None, {})

        assert node.handlers is not None
        if method_key in node.handlers:
            return (200, node.handlers[method_key], params)
        if node.handlers:
            return (405, None, {})
        if node.wildcard_name is not None and node.wildcard_handlers:
            params[node.wildcard_name] = ""
            if method_key in node.wildcard_handlers:
                return (200, node.wildcard_handlers[method_key], params)
            return (405, None, {})
        return (404, None, {})


def run_experiment() -> dict[str, Any]:
    router = RouteMatcher()
    router.add_route("GET", "/users/me", "get_current_user")
    router.add_route("GET", "/users/{user_id}", "get_user")
    router.add_route("GET", "/users/{user_id}/posts/{slug}", "get_post")
    router.add_route("GET", "/static/*filepath", "serve_static")

    checks = {
        "static_precedence": router.match("GET", "/users/me"),
        "param_capture": router.match("GET", "/users/42/posts/hello"),
        "wildcard": router.match("GET", "/static/js/app.min.js"),
        "method_mismatch": router.match("DELETE", "/users/42"),
        "not_found": router.match("GET", "/missing/route"),
    }
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"route_count": 4, "check_count": len(checks)},
        metrics={k: {"status": v[0], "handler": v[1], "params": v[2]} for k, v in checks.items()},
        observations=[
            "Static /users/me shadowed parameterized /users/{user_id} deterministically.",
            "Unsupported method on a matched path returned 405 rather than 404.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
