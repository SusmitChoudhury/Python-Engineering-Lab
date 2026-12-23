"""IP address classifier for private, loopback, multicast, and special ranges."""

from __future__ import annotations

import ipaddress
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-004",
    "title": "IP Address Classifier",
    "category": "systems_networking",
    "problem_statement": (
        "Classify IPv4 and IPv6 addresses into IANA special-use categories including private, "
        "loopback, link-local, multicast, reserved, unspecified, documentation, and global."
    ),
    "explanation": (
        "Parses the input with stdlib ipaddress, evaluates special-purpose predicates, checks "
        "RFC 5737 / RFC 3849 documentation prefixes and RFC 6598 CGNAT (100.64.0.0/10), and "
        "assigns a single primary scope label alongside full boolean flags."
    ),
    "time_complexity": "O(1) per IP address",
    "space_complexity": "O(1) auxiliary space",
    "applications": [
        "Network telemetry enrichment and log labeling",
        "SSRF boundary classification",
        "Firewall policy sanity checks",
    ],
    "limitations": [
        "Static IANA classification cannot detect BGP hijacks, VPNs, or NAT topology.",
        "IPv4-mapped IPv6 addresses report version 6 unless explicitly unwrapped.",
    ],
    "example_input": "ips=['127.0.0.1', '100.64.0.1', '8.8.8.8', 'fe80::1']",
    "example_output": "['loopback', 'cgnat', 'global', 'link_local']",
}

CGNAT_NET = ipaddress.IPv4Network("100.64.0.0/10")
DOC_NETS = (
    ipaddress.IPv4Network("192.0.2.0/24"),
    ipaddress.IPv4Network("198.51.100.0/24"),
    ipaddress.IPv4Network("203.0.113.0/24"),
    ipaddress.IPv6Network("2001:db8::/32"),
)


def classify_ip(address: str) -> dict[str, Any]:
    """Return classification flags and a primary category for an IP address."""
    ip = ipaddress.ip_address(address.strip())
    is_cgnat = isinstance(ip, ipaddress.IPv4Address) and ip in CGNAT_NET
    is_doc = any(ip in net for net in DOC_NETS if ip.version == net.version)
    flags = {
        "is_loopback": ip.is_loopback,
        "is_link_local": ip.is_link_local,
        "is_multicast": ip.is_multicast,
        "is_unspecified": ip.is_unspecified,
        "is_cgnat": is_cgnat,
        "is_documentation": is_doc,
        "is_private": ip.is_private,
        "is_reserved": ip.is_reserved,
        "is_global": ip.is_global and not is_cgnat and not is_doc,
    }
    if ip.is_unspecified:
        category = "unspecified"
    elif ip.is_loopback:
        category = "loopback"
    elif ip.is_link_local:
        category = "link_local"
    elif ip.is_multicast:
        category = "multicast"
    elif is_doc:
        category = "documentation"
    elif is_cgnat:
        category = "cgnat"
    elif ip.is_private:
        category = "private"
    elif ip.is_reserved:
        category = "reserved"
    else:
        category = "global"

    return {
        "address": str(ip),
        "version": ip.version,
        "category": category,
        "flags": flags,
    }


def run_experiment() -> dict[str, Any]:
    samples = [
        "127.0.0.1",
        "10.0.0.5",
        "100.64.12.3",
        "169.254.1.1",
        "224.0.0.251",
        "198.51.100.42",
        "203.0.113.7",
        "93.184.216.34",
        "2001:db8::cafe",
        "fe80::1",
    ]
    results = [classify_ip(addr) for addr in samples]
    by_category: dict[str, int] = {}
    for row in results:
        cat = str(row["category"])
        by_category[cat] = by_category.get(cat, 0) + 1
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"sample_count": len(samples)},
        metrics={
            "category_counts": by_category,
            "classifications": {str(r["address"]): r["category"] for r in results},
        },
        observations=[
            "RFC 6598 CGNAT space (100.64.0.0/10) was separated from ordinary global addresses.",
            "Both IPv4 and IPv6 documentation ranges mapped to category 'documentation'.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
