"""Unit tests for all Automation experiments (AU-001 through AU-006)."""

from __future__ import annotations

from pathlib import Path

import pytest
from experiments.automation.api_integration import ResilientAPIClient, _start_mock_server
from experiments.automation.csv_processing import DEFAULT_FIXTURE as CSV_FIXTURE
from experiments.automation.csv_processing import process_events_csv
from experiments.automation.data_validation import partition_records
from experiments.automation.file_management import find_duplicates, index_by_extension, safe_join
from experiments.automation.json_processing import (
    canonical_digest,
    deep_merge,
    diff_json,
    get_by_path,
)
from experiments.automation.log_analysis import DEFAULT_FIXTURE as LOG_FIXTURE
from experiments.automation.log_analysis import analyze_log_lines


def test_file_management_duplicates_and_safe_join(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_bytes(b"identical")
    (tmp_path / "b.txt").write_bytes(b"identical")
    (tmp_path / "c.json").write_bytes(b"{}")
    dups = find_duplicates(tmp_path)
    assert len(dups) == 1
    assert len(next(iter(dups.values()))) == 2
    assert index_by_extension(tmp_path) == {".json": 1, ".txt": 2}
    with pytest.raises(ValueError):
        safe_join(tmp_path, "../escape.txt")


def test_csv_processing_normalizes_and_quarantines() -> None:
    summary = process_events_csv(CSV_FIXTURE)
    assert summary["total_rows"] == 16
    assert summary["quarantined_rows"] == 2
    assert "ingest" in summary["services"]


def test_json_processing_merge_diff_and_digest() -> None:
    base = {"a": {"x": 1, "y": 2}, "b": [1, 2]}
    merged = deep_merge(base, {"a": {"y": 99}, "c": True})
    assert get_by_path(base, "a.y") == 2
    assert get_by_path(merged, "a.y") == 99
    changes = diff_json(base, merged)
    assert {c["path"] for c in changes} == {"a.y", "c"}
    assert canonical_digest({"x": 1, "y": 2}) == canonical_digest({"y": 2, "x": 1})


def test_log_analysis_extracts_errors_and_percentiles() -> None:
    lines = LOG_FIXTURE.read_text(encoding="utf-8").splitlines()
    report = analyze_log_lines(lines)
    assert report["total_parsed"] == 12
    assert report["level_counts"]["ERROR"] == 3
    assert report["p95_latency_ms"] >= report["p50_latency_ms"]
    assert "billing:upstream_timeout" in report["top_error_signatures"]


def test_api_integration_retries_503_and_paginates() -> None:
    server, thread, state = _start_mock_server()
    try:
        client = ResilientAPIClient(f"http://127.0.0.1:{server.server_address[1]}", backoff_s=0.005)
        items = client.fetch_all_pages("/items")
        assert len(items) == 4
        assert client.retries_performed == 1
        assert state["calls"] == 3
        client.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_data_validation_partitions_clean_and_invalid() -> None:
    records = [
        {"event_id": "1", "email": "valid@example.com", "timestamp": "2026-12-01T10:00:00Z", "latency_ms": 20, "status_code": 200, "retries": 0},
        {"event_id": "2", "email": "invalid", "timestamp": "bad", "latency_ms": -1, "status_code": 900, "retries": 0},
        {"event_id": "3", "email": "ok@example.com", "timestamp": "2026-12-01T10:00:00Z", "latency_ms": 10, "status_code": 200, "retries": 15},
    ]
    accepted, quarantined = partition_records(records)
    assert len(accepted) == 1
    assert len(quarantined) == 2
