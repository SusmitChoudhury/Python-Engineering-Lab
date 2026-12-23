"""SSRF URL host allowlist and private/internal CIDR blocker."""

from __future__ import annotations

import ipaddress
from typing import Any
from urllib.parse import urlsplit

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-016",
    "title": "SSRF Allowlist Validator",
    "category": "security_cryptography",
    "problem_statement": (
        "Block server-side request forgery (SSRF) targets by enforcing HTTPS/HTTP schemes, "
        "exact hostname allowlists, and rejecting loopback, private, link-local, metadata, "
        "and CGNAT IP literals."
    ),
    "explanation": (
        "Parses the target URL with urlsplit, rejects non-HTTP(S) schemes and embedded "
        "credentials, blocks cloud metadata hosts (169.254.169.254), validates IP literals "
        "against non-public CIDR blocks, and matches domain names against an explicit allowlist."
    ),
    "time_complexity": "O(A + C) for A allowlist hosts and C blocked CIDR rules",
    "space_complexity": "O(1) auxiliary space",
    "applications": [
        "Webhook egress dispatchers",
        "URL preview and avatar fetchers",
        "Cloud metadata endpoint (IMDS) protection",
    ],
    "limitations": [
        "Static offline validator does not resolve DNS; live callers must also pin resolved IPs to stop DNS rebinding.",
        "Does not follow HTTP 30x redirects automatically; re-validate every redirect hop.",
    ],
    "example_input": "validate_url('http://169.254.169.254/latest/meta-data/', {'api.example.com'})",
    "example_output": "(False, 'blocked_non_public_ip')",
}

BLOCKED_NETS = (
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("100.64.0.0/10"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
)
BLOCKED_HOSTS = {"localhost", "localhost.localdomain", "metadata.google.internal"}


def validate_outbound_url(
    url: str, allowed_hosts: set[str], *, require_https: bool = True
) -> tuple[bool, str]:
    """Validate an outbound URL offline against SSRF rules."""
    parts = urlsplit(url.strip())
    scheme = parts.scheme.lower()
    allowed_schemes = {"https"} if require_https else {"http", "https"}
    if scheme not in allowed_schemes:
        return (False, "disallowed_scheme")
    if parts.username is not None or parts.password is not None:
        return (False, "embedded_credentials")
    host = (parts.hostname or "").lower().rstrip(".")
    if not host:
        return (False, "missing_host")
    if host in BLOCKED_HOSTS:
        return (False, "blocked_hostname")

    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        ip = None

    if ip is not None and (any(ip in net for net in BLOCKED_NETS if ip.version == net.version) or not ip.is_global):
        return (False, "blocked_non_public_ip")

    allowed_lower = {h.lower().rstrip(".") for h in allowed_hosts}
    if host not in allowed_lower:
        return (False, "host_not_allowlisted")
    return (True, "ok")


def run_experiment() -> dict[str, Any]:
    allow = {"api.github.com", "hooks.example.org"}
    urls = [
        "https://api.github.com/repos/org/proj",
        "http://api.github.com/repos",
        "https://169.254.169.254/latest/meta-data/",
        "https://127.0.0.1:8080/admin",
        "https://10.0.0.5/internal",
        "https://user:pass@api.github.com/",
        "https://evil.example/exfil",
    ]
    results = {u: validate_outbound_url(u, allow) for u in urls}
    blocked = sum(1 for ok, _ in results.values() if not ok)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"allowlist": sorted(allow), "require_https": True},
        metrics={
            "allowed_count": len(urls) - blocked,
            "blocked_count": blocked,
            "decisions": {u: {"ok": ok, "reason": r} for u, (ok, r) in results.items()},
        },
        observations=[
            "Only the allowlisted HTTPS endpoint passed validation.",
            "IMDS metadata IP, loopback, RFC1918 private IP, HTTP downgrade, and credentials were blocked.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
