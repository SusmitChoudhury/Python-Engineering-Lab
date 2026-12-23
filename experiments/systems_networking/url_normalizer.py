"""RFC-style URL canonicalizer and query parameter sorter."""

from __future__ import annotations

import posixpath
from typing import Any
from urllib.parse import parse_qsl, quote, unquote, urlencode, urlsplit, urlunsplit

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-002",
    "title": "URL Normalizer",
    "category": "systems_networking",
    "problem_statement": (
        "Canonicalize URLs so equivalent representations map to one deterministic string "
        "by normalizing scheme, host, default port, dot-segments, encoding, and query order."
    ),
    "explanation": (
        "Normalization lowercases scheme and hostname, drops default ports (80 for HTTP, "
        "443 for HTTPS), collapses path dot-segments, re-encodes unreserved characters "
        "consistently, removes fragments when requested, and sorts query key/value pairs."
    ),
    "time_complexity": "O(n + q log q) for URL length n and q query parameters",
    "space_complexity": "O(n) for normalized URL components",
    "applications": [
        "HTTP cache key deduplication",
        "Web crawler frontier visited sets",
        "Canonical link verification and SEO checks",
    ],
    "limitations": [
        "Assumes query parameter order is semantically insignificant when sorting.",
        "Handles standard http/https/ws/wss default ports only; IDNA punycode is basic lowercase.",
    ],
    "example_input": "HTTPS://Example.COM:443/a/./b/../c?z=1&a=2#top",
    "example_output": "https://example.com/a/c?a=2&z=1",
}

DEFAULT_PORTS = {"http": 80, "https": 443, "ws": 80, "wss": 443}


def normalize_url(url: str, *, drop_fragment: bool = True, sort_query: bool = True) -> str:
    """Return an RFC-style canonical form of a URL string."""
    parts = urlsplit(url.strip())
    scheme = parts.scheme.lower()
    if not scheme:
        raise ValueError(f"URL is missing scheme: {url!r}")

    hostname = (parts.hostname or "").lower()
    if ":" in hostname and not hostname.startswith("["):
        hostname = f"[{hostname}]"
    port = parts.port
    auth = ""
    if parts.username is not None:
        auth = quote(unquote(parts.username), safe="")
        if parts.password is not None:
            auth = f"{auth}:{quote(unquote(parts.password), safe='')}"
        auth = f"{auth}@"

    netloc = f"{auth}{hostname}"
    if port is not None and DEFAULT_PORTS.get(scheme) != port:
        netloc = f"{netloc}:{port}"

    raw_path = unquote(parts.path or "/")
    trailing = raw_path.endswith("/") and raw_path != "/"
    collapsed = posixpath.normpath(raw_path)
    if not collapsed.startswith("/"):
        collapsed = f"/{collapsed}"
    if trailing and not collapsed.endswith("/"):
        collapsed = f"{collapsed}/"
    path = quote(collapsed, safe="/-._~!$&'()*+,;=:@")

    query_pairs = parse_qsl(parts.query, keep_blank_values=True)
    if sort_query:
        query_pairs.sort()
    query = urlencode(query_pairs, doseq=False)

    fragment = "" if drop_fragment else parts.fragment
    return urlunsplit((scheme, netloc, path, query, fragment))


def run_experiment() -> dict[str, Any]:
    samples = [
        "HTTPS://Example.COM:443/api/v1/./users/../items?b=2&a=1#section",
        "https://example.com/api/v1/items?a=1&b=2",
        "http://service.local:80/%7Ealice//docs/?k=v&k=a",
    ]
    normalized = [normalize_url(item) for item in samples]
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"sample_count": len(samples), "drop_fragment": True, "sort_query": True},
        metrics={
            "normalized_urls": normalized,
            "first_two_equivalent": normalized[0] == normalized[1],
            "unique_canonical_count": len(set(normalized)),
        },
        observations=[
            "The first two distinct URL strings collapsed to the exact same canonical key.",
            "Default ports (443 and 80) and dot-segments were removed cleanly.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
