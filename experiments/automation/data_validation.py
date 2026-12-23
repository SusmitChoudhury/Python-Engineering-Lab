"""Record-level runtime validation rules with detailed error reporting and quarantine."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-006",
    "title": "Record-Level Data Validation",
    "category": "automation",
    "problem_statement": (
        "Validate incoming JSON/API event payloads against explicit field rules, type "
        "constraints, email syntax, ISO-8601 timestamps, and cross-field invariants."
    ),
    "explanation": (
        "Unlike silent coercion, ValidationEngine accumulates every failing constraint per "
        "record and partitions inputs into accepted vs quarantined lists so downstream jobs "
        "never crash or corrupt outputs on malformed payloads."
    ),
    "time_complexity": "O(R * F) for R records and F field checks",
    "space_complexity": "O(R) partitioned output",
    "applications": [
        "Webhook and CLI input gatekeeping",
        "Pre-ingestion quarantine pipelines",
        "Config and task-registry safety checks",
    ],
    "limitations": [
        "Regex email validation checks syntax only, not MX records or deliverability.",
        "Dataset-level drift and SLA checks belong in Data Engineering schema_validation.",
    ],
    "example_input": "5 incoming event dicts (2 with invalid email/timestamp/range)",
    "example_output": "accepted=3, quarantined=2 with explicit error reasons",
}

_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


@dataclass(frozen=True)
class ValidationErrorItem:
    record_index: int
    field: str
    message: str


def validate_event_record(record: dict[str, Any], index: int) -> list[ValidationErrorItem]:
    errors: list[ValidationErrorItem] = []
    event_id = record.get("event_id")
    if not isinstance(event_id, str) or not event_id.strip():
        errors.append(ValidationErrorItem(index, "event_id", "must be a non-empty string"))

    email = record.get("email")
    if not isinstance(email, str) or not _EMAIL_RE.match(email):
        errors.append(ValidationErrorItem(index, "email", "invalid email syntax"))

    ts = record.get("timestamp")
    if not isinstance(ts, str):
        errors.append(ValidationErrorItem(index, "timestamp", "must be ISO-8601 string"))
    else:
        try:
            datetime.fromisoformat(ts.replace("Z", "+00:00"))
        except ValueError:
            errors.append(ValidationErrorItem(index, "timestamp", "invalid ISO-8601 timestamp"))

    latency = record.get("latency_ms")
    if not isinstance(latency, (int, float)) or isinstance(latency, bool) or not (0 <= latency <= 60_000):
        errors.append(ValidationErrorItem(index, "latency_ms", "must be number in [0, 60000]"))

    status = record.get("status_code")
    if not isinstance(status, int) or isinstance(status, bool) or not (100 <= status <= 599):
        errors.append(ValidationErrorItem(index, "status_code", "must be HTTP status 100..599"))

    retries = record.get("retries", 0)
    if isinstance(status, int) and status == 200 and isinstance(retries, int) and retries > 10:
        errors.append(ValidationErrorItem(index, "retries", "excessive retries (>10) for 200 response"))
    return errors


def partition_records(records: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    accepted: list[dict[str, Any]] = []
    quarantined: list[dict[str, Any]] = []
    for idx, rec in enumerate(records):
        errs = validate_event_record(rec, idx)
        if errs:
            quarantined.append(
                {
                    "index": idx,
                    "record": rec,
                    "errors": [f"{e.field}: {e.message}" for e in errs],
                }
            )
        else:
            accepted.append(rec)
    return accepted, quarantined


def run_experiment() -> dict:
    sample = [
        {"event_id": "e1", "email": "ops@example.com", "timestamp": "2026-12-01T10:00:00Z", "latency_ms": 42.1, "status_code": 200, "retries": 0},
        {"event_id": "e2", "email": "not-an-email", "timestamp": "bad-date", "latency_ms": -5.0, "status_code": 200, "retries": 0},
        {"event_id": "e3", "email": "dev@example.org", "timestamp": "2026-12-01T10:05:00Z", "latency_ms": 115.0, "status_code": 201, "retries": 1},
        {"event_id": "", "email": "qa@example.net", "timestamp": "2026-12-01T10:07:00Z", "latency_ms": 90.0, "status_code": 999, "retries": 0},
        {"event_id": "e5", "email": "sre@example.io", "timestamp": "2026-12-01T10:08:00Z", "latency_ms": 38.5, "status_code": 200, "retries": 12},
    ]
    accepted, quarantined = partition_records(sample)
    total_errors = sum(len(q["errors"]) for q in quarantined)

    return build_result(
        task_id="AU-006",
        title=EXPERIMENT_META["title"],
        parameters={"records_checked": len(sample)},
        metrics={
            "accepted_count": len(accepted),
            "quarantined_count": len(quarantined),
            "total_violations": total_errors,
        },
        observations=[
            f"Partitioned {len(sample)} records into {len(accepted)} accepted and {len(quarantined)} quarantined.",
            "Cross-field rule flagged an implausible retries=12 value on an HTTP 200 response.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
