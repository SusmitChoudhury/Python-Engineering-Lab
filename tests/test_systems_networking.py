"""Unit tests for Systems & Networking experiments (SN-001 through SN-031)."""

from __future__ import annotations

import importlib

import pytest
from experiments.systems_networking.checksum_suite import (
    adler32_checksum,
    crc32_checksum,
    fletcher16_checksum,
)
from experiments.systems_networking.cidr_calculator import calculate_cidr, cidrs_overlap
from experiments.systems_networking.consistent_hashing import ConsistentHashRing
from experiments.systems_networking.dns_wire_codec import decode_dns_name, encode_dns_name
from experiments.systems_networking.http_request_parser import parse_http_request
from experiments.systems_networking.length_prefix_framing import FrameDecoder, encode_frame
from experiments.systems_networking.merkle_tree_sync import build_merkle_tree, diff_merkle_trees
from experiments.systems_networking.vector_clock import VectorClock

SN_MODULES: list[tuple[str, str]] = [
    ("http_request_parser", "SN-001"),
    ("url_normalizer", "SN-002"),
    ("cidr_calculator", "SN-003"),
    ("ip_classifier", "SN-004"),
    ("dns_wire_codec", "SN-005"),
    ("tcp_congestion_sim", "SN-006"),
    ("consistent_hashing", "SN-007"),
    ("load_balancer", "SN-008"),
    ("route_matcher", "SN-009"),
    ("retry_jitter", "SN-010"),
    ("leaky_bucket", "SN-011"),
    ("bloom_cache_gate", "SN-012"),
    ("connection_pool", "SN-013"),
    ("event_loop_sim", "SN-014"),
    ("length_prefix_framing", "SN-015"),
    ("checksum_suite", "SN-016"),
    ("ring_packet_buffer", "SN-017"),
    ("keepalive_sweeper", "SN-018"),
    ("service_discovery", "SN-019"),
    ("quorum_simulator", "SN-020"),
    ("bully_election", "SN-021"),
    ("vector_clock", "SN-022"),
    ("lamport_clock", "SN-023"),
    ("gossip_protocol", "SN-024"),
    ("merkle_tree_sync", "SN-025"),
    ("two_phase_commit", "SN-026"),
    ("wal_recovery", "SN-027"),
    ("lsm_memtable", "SN-028"),
    ("raft_log_sim", "SN-029"),
    ("prometheus_metrics", "SN-030"),
    ("dns_cache_ttl", "SN-031"),
]


@pytest.mark.parametrize("stem,tid", SN_MODULES, ids=[s for s, _ in SN_MODULES])
def test_systems_networking_experiment_runs(stem: str, tid: str) -> None:
    mod = importlib.import_module(f"experiments.systems_networking.{stem}")
    res = mod.run_experiment()
    assert res["status"] == "ok"
    assert res["task_id"] == tid
    assert res["metrics"]
    assert res["observations"]
    assert res["limitations"]


def test_http_request_parser_extracts_method_headers_body() -> None:
    raw = "POST /v1/jobs HTTP/1.1\r\nHost: lab.local\r\nContent-Type: application/json\r\n\r\n{\"id\":1}"
    parsed = parse_http_request(raw)
    assert parsed.method == "POST"
    assert parsed.target == "/v1/jobs"
    assert parsed.headers["host"] == "lab.local"
    assert parsed.body == '{"id":1}'


def test_cidr_and_dns_wire_roundtrip() -> None:
    info = calculate_cidr("10.20.0.0/24")
    assert info["usable_hosts"] == 254
    assert cidrs_overlap("10.20.0.0/24", "10.20.0.128/25") is True
    assert cidrs_overlap("10.20.0.0/24", "10.20.1.0/24") is False
    wire = encode_dns_name("api.github.com")
    decoded, offset = decode_dns_name(wire)
    assert decoded == "api.github.com"
    assert offset == len(wire)


def test_consistent_hashing_framing_checksums_merkle_and_clocks() -> None:
    ring = ConsistentHashRing(vnodes=16)
    for node in ("n1", "n2", "n3"):
        ring.add_node(node)
    assert ring.get_node("session-42") in {"n1", "n2", "n3"}

    decoder = FrameDecoder()
    stream = encode_frame(b"alpha") + encode_frame(b"beta")
    assert decoder.feed(stream[:3]) == []
    assert decoder.feed(stream[3:]) == [b"alpha", b"beta"]

    assert crc32_checksum(b"abc") != crc32_checksum(b"abd")
    assert adler32_checksum(b"abc") > 0
    assert fletcher16_checksum(b"abc") > 0

    t1 = build_merkle_tree([b"a", b"b", b"c", b"d"])
    t2 = build_merkle_tree([b"a", b"X", b"c", b"d"])
    assert diff_merkle_trees(t1, t2)[0] == [1]

    c1 = VectorClock({"a": 1, "b": 0})
    c2 = VectorClock({"a": 1, "b": 2})
    assert c1.compare(c2) == "before"
