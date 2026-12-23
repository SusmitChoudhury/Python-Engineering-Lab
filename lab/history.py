"""Execution history ledger, failure log, and deduplication store."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from lab.config import HISTORY_PATH, atomic_write_json


def load_history(path: Path = HISTORY_PATH) -> list[dict[str, Any]]:
    """Load persisted execution history records."""
    if not path.exists():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(raw, dict) and isinstance(raw.get("executions"), list):
        return list(raw["executions"])
    if isinstance(raw, list):
        return list(raw)
    return []


def append_execution(
    record: dict[str, Any],
    path: Path = HISTORY_PATH,
) -> list[dict[str, Any]]:
    """Append an execution record atomically, preventing exact duplicate run_ids."""
    records = load_history(path)
    existing_ids = {str(item.get("run_id")) for item in records}
    if str(record.get("run_id")) not in existing_ids:
        records.append(record)
    records.sort(key=lambda r: str(r.get("started_at", "")), reverse=True)
    atomic_write_json(
        path,
        {
            "schema_version": 1,
            "updated_at": datetime.now(UTC).isoformat(),
            "total_executions": len(records),
            "executions": records,
        },
    )
    return records


def get_dedup_keys(records: list[dict[str, Any]]) -> set[str]:
    """Return dedup keys of previously completed executions (and same-day attempts)."""
    return {str(item["dedup_key"]) for item in records if item.get("dedup_key")}


def get_recent_records(
    records: list[dict[str, Any]],
    days: int = 7,
    reference_utc: datetime | None = None,
) -> list[dict[str, Any]]:
    """Return execution records within the trailing window of `days`."""
    ref = reference_utc or datetime.now(UTC)
    cutoff = ref - timedelta(days=days)
    recent: list[dict[str, Any]] = []
    for rec in records:
        ts_raw = rec.get("started_at")
        if not ts_raw:
            continue
        try:
            dt = datetime.fromisoformat(str(ts_raw).replace("Z", "+00:00"))
        except ValueError:
            continue
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        if cutoff <= dt <= ref + timedelta(days=1):
            recent.append(rec)
    return recent


def summarize_history(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute exact real summary statistics from execution records."""
    successful = [r for r in records if r.get("status") == "completed"]
    failed = [r for r in records if r.get("status") == "failed"]
    skipped = [r for r in records if r.get("status") == "skipped"]
    durations = [float(r.get("duration_ms", 0.0)) for r in records if r.get("duration_ms") is not None]
    avg_duration = round(sum(durations) / len(durations), 2) if durations else 0.0
    total_tests_passed = sum(int(r.get("tests_passed", 0)) for r in records)
    total_tests_failed = sum(int(r.get("tests_failed", 0)) for r in records)

    return {
        "total_runs": len(records),
        "successful_runs": len(successful),
        "failed_runs": len(failed),
        "skipped_runs": len(skipped),
        "success_rate_pct": round((len(successful) / len(records)) * 100, 1) if records else 0.0,
        "average_duration_ms": avg_duration,
        "total_tests_passed": total_tests_passed,
        "total_tests_failed": total_tests_failed,
        "last_run_at": records[0].get("started_at") if records else None,
        "last_status": records[0].get("status") if records else None,
    }
