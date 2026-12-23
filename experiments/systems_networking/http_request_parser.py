"""Raw HTTP/1.1 request and header parser."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-001",
    "title": "HTTP/1.1 Request Parser",
    "category": "systems_networking",
    "problem_statement": (
        "Parse a raw HTTP/1.1 request message into its method, target, protocol version, "
        "case-normalized headers, and body while enforcing RFC-style structural checks."
    ),
    "explanation": (
        "The parser splits the message on the CRLF blank-line separator between the header "
        "section and body, validates the three-token request line and HTTP/1.x token, "
        "lowercases header names per RFC 9110, and merges repeated header values with commas."
    ),
    "time_complexity": "O(n) over raw request byte length",
    "space_complexity": "O(n) for parsed headers and body copy",
    "applications": [
        "Reverse proxies and API gateways",
        "Protocol fuzzing and conformance harnesses",
        "Minimal embedded HTTP servers",
    ],
    "limitations": [
        "Does not decode chunked transfer encoding or folded obsolete headers.",
        "Assumes UTF-8/ASCII-compatible header lines rather than strict ISO-8859-1 bytes.",
    ],
    "example_input": "POST /v1/items?limit=5 HTTP/1.1\\r\\nHost: api.example\\r\\nContent-Length: 7\\r\\n\\r\\nhello=1",
    "example_output": "method='POST', target='/v1/items?limit=5', headers={'host': 'api.example', ...}",
}


@dataclass(frozen=True)
class ParsedHttpRequest:
    method: str
    target: str
    version: str
    headers: dict[str, str]
    body: str


def parse_http_request(raw: str) -> ParsedHttpRequest:
    """Parse a raw HTTP/1.1 request string into a structured object."""
    if "\r\n\r\n" in raw:
        head, body = raw.split("\r\n\r\n", 1)
        lines = head.split("\r\n")
    elif "\n\n" in raw:
        head, body = raw.split("\n\n", 1)
        lines = head.split("\n")
    else:
        raise ValueError("Missing blank line separating HTTP headers and body")

    if not lines or not lines[0].strip():
        raise ValueError("Empty HTTP request line")

    parts = lines[0].split(" ")
    if len(parts) != 3:
        raise ValueError(f"Malformed request line: {lines[0]!r}")
    method, target, version = parts
    if not method.isalpha() or not method.isupper():
        raise ValueError(f"Invalid HTTP method: {method!r}")
    if not target.startswith(("/", "http://", "https://")) and target != "*":
        raise ValueError(f"Invalid request target: {target!r}")
    if not version.startswith("HTTP/1."):
        raise ValueError(f"Unsupported HTTP version: {version!r}")

    headers: dict[str, str] = {}
    for line in lines[1:]:
        if ":" not in line:
            raise ValueError(f"Malformed header line: {line!r}")
        name, value = line.split(":", 1)
        key = name.strip().lower()
        if not key or any(ch.isspace() for ch in name):
            raise ValueError(f"Invalid header name: {name!r}")
        cleaned = value.strip()
        headers[key] = f"{headers[key]}, {cleaned}" if key in headers else cleaned

    if "content-length" in headers:
        expected_len = int(headers["content-length"])
        if len(body.encode("utf-8")) != expected_len:
            raise ValueError(
                f"Content-Length mismatch: declared {expected_len}, actual {len(body.encode('utf-8'))}"
            )
    return ParsedHttpRequest(method, target, version, headers, body)


def run_experiment() -> dict[str, Any]:
    sample = (
        "POST /v1/orders?dry_run=true HTTP/1.1\r\n"
        "Host: shop.local\r\n"
        "Accept: application/json\r\n"
        "X-Tag: alpha\r\n"
        "X-Tag: beta\r\n"
        "Content-Length: 14\r\n"
        "\r\n"
        '{"sku":"A-10"}'
    )
    req = parse_http_request(sample)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"raw_length_bytes": len(sample.encode("utf-8"))},
        metrics={
            "method": req.method,
            "target": req.target,
            "version": req.version,
            "header_count": len(req.headers),
            "merged_x_tag": req.headers["x-tag"],
            "body_length": len(req.body),
        },
        observations=[
            "Repeated X-Tag headers were combined in order with comma separation.",
            "Content-Length matched the UTF-8 byte length of the parsed body.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
