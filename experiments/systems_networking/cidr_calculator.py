"""IPv4 CIDR subnet mask, broadcast, and host range calculator."""

from __future__ import annotations

import ipaddress
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-003",
    "title": "IPv4 CIDR Calculator",
    "category": "systems_networking",
    "problem_statement": (
        "Compute network address, netmask, wildcard mask, broadcast address, usable host "
        "range, and overlap/subnet relationships for IPv4 CIDR blocks."
    ),
    "explanation": (
        "Using 32-bit integer arithmetic backed by stdlib ipaddress validation, prefix length "
        "p yields a mask with p leading 1-bits. RFC 3021 /31 links treat both addresses as "
        "usable, and /32 represents a single host route."
    ),
    "time_complexity": "O(1) per CIDR calculation",
    "space_complexity": "O(1) auxiliary space",
    "applications": [
        "VPC and Kubernetes pod subnet planning",
        "Firewall rule deduplication and overlap audits",
        "Routing table prefix inspection",
    ],
    "limitations": [
        "Focuses on IPv4 CIDR blocks; IPv6 prefix allocation is not computed here.",
        "Assumes standard non-contiguous masks are disallowed per RFC 4632.",
    ],
    "example_input": "cidr='10.20.4.19/26'",
    "example_output": "network='10.20.4.0/26', broadcast='10.20.4.63', usable_hosts=62",
}


def calculate_cidr(cidr: str) -> dict[str, Any]:
    """Return subnet metadata for an IPv4 CIDR string (strict=False)."""
    net = ipaddress.IPv4Network(cidr, strict=False)
    prefix = net.prefixlen
    total = net.num_addresses
    net_int = int(net.network_address)
    bcast_int = int(net.broadcast_address)

    if prefix == 32:
        usable = 1
        first_host = str(net.network_address)
        last_host = str(net.network_address)
    elif prefix == 31:
        usable = 2
        first_host = str(net.network_address)
        last_host = str(net.broadcast_address)
    else:
        usable = total - 2
        first_host = str(ipaddress.IPv4Address(net_int + 1))
        last_host = str(ipaddress.IPv4Address(bcast_int - 1))

    return {
        "network": str(net),
        "network_address": str(net.network_address),
        "broadcast_address": str(net.broadcast_address),
        "netmask": str(net.netmask),
        "wildcard_mask": str(net.hostmask),
        "prefix_length": prefix,
        "total_addresses": total,
        "usable_hosts": usable,
        "first_usable": first_host,
        "last_usable": last_host,
    }


def cidrs_overlap(cidr_a: str, cidr_b: str) -> bool:
    """Return True if two IPv4 CIDR blocks share any IP address."""
    return ipaddress.IPv4Network(cidr_a, strict=False).overlaps(
        ipaddress.IPv4Network(cidr_b, strict=False)
    )


def split_cidr(cidr: str, new_prefix: int) -> list[str]:
    """Subdivide an IPv4 CIDR block into smaller subnets of length new_prefix."""
    net = ipaddress.IPv4Network(cidr, strict=False)
    if new_prefix < net.prefixlen or new_prefix > 32:
        raise ValueError(f"new_prefix must be in [{net.prefixlen}, 32]")
    return [str(sub) for sub in net.subnets(new_prefix=new_prefix)]


def run_experiment() -> dict[str, Any]:
    info = calculate_cidr("10.20.4.19/26")
    ptp = calculate_cidr("192.0.2.10/31")
    parts = split_cidr("10.20.4.0/26", 28)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"primary_cidr": "10.20.4.19/26", "split_prefix": 28},
        metrics={
            "primary_subnet": info,
            "ptp_31_usable_hosts": ptp["usable_hosts"],
            "split_subnet_count": len(parts),
            "split_subnets": parts,
            "overlap_check": cidrs_overlap("10.20.4.0/26", "10.20.4.48/28"),
        },
        observations=[
            "Host bits in 10.20.4.19/26 were masked to canonical network 10.20.4.0/26.",
            "RFC 3021 /31 link preserved both addresses as usable point-to-point endpoints.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
