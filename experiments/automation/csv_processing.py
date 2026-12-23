"""Streaming CSV processing: dialect-safe parsing, aggregation, and anomaly filtering."""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-002",
    "title": "Streaming CSV Processing",
    "category": "automation",
    "problem_statement": (
        "Parse real-world CSV exports row-by-row with whitespace normalization, safe "
        "numeric coercion, missing-value accounting, and grouped SLA latency summaries."
    ),
    "explanation": (
        "Uses Python's stdlib csv.DictReader as a streaming iterator so memory stays "
        "bounded to per-group accumulators rather than loading entire files into RAM. "
        "Malformed or negative latency readings are quarantined separately from healthy metrics."
    ),
    "time_complexity": "O(rows)",
    "space_complexity": "O(groups)",
    "applications": [
        "Daily operational export aggregation",
        "Automated CSV hygiene audits before database import",
        "Lightweight zero-dependency CLI utilities",
    ],
    "limitations": [
        "Assumes UTF-8 encoding (or UTF-8-SIG BOM); legacy encodings need explicit mapping.",
        "Median/percentile computation requires storing samples or using approximate sketches.",
    ],
    "example_input": "data/fixtures/service_events.csv (16 rows with missing & negative values)",
    "example_output": "per-service avg latency, error counts, quarantined rows",
}

DEFAULT_FIXTURE = Path(__file__).resolve().parents[2] / "data" / "fixtures" / "service_events.csv"


def process_events_csv(csv_path: Path) -> dict[str, Any]:
    groups: dict[str, dict[str, float]] = defaultdict(
        lambda: {"count": 0.0, "sum_latency": 0.0, "errors": 0.0}
    )
    quarantined = 0
    total_rows = 0

    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            total_rows += 1
            service = (row.get("service") or "").strip().lower()
            raw_latency = (row.get("latency_ms") or "").strip()
            raw_status = (row.get("status_code") or "").strip()
            if not service or not raw_latency:
                quarantined += 1
                continue
            try:
                latency = float(raw_latency)
                status = int(raw_status)
            except ValueError:
                quarantined += 1
                continue
            if latency < 0:
                quarantined += 1
                continue

            g = groups[service]
            g["count"] += 1
            g["sum_latency"] += latency
            if status >= 400:
                g["errors"] += 1

    summary = {
        svc: {
            "count": int(vals["count"]),
            "avg_latency_ms": round(vals["sum_latency"] / vals["count"], 2),
            "error_count": int(vals["errors"]),
        }
        for svc, vals in sorted(groups.items())
    }
    return {"total_rows": total_rows, "quarantined_rows": quarantined, "services": summary}


def run_experiment() -> dict:
    result = process_events_csv(DEFAULT_FIXTURE)
    return build_result(
        task_id="AU-002",
        title=EXPERIMENT_META["title"],
        parameters={"fixture": DEFAULT_FIXTURE.name},
        metrics={
            "total_rows": result["total_rows"],
            "quarantined_rows": result["quarantined_rows"],
            "valid_rows": result["total_rows"] - result["quarantined_rows"],
            "service_count": len(result["services"]),
            "services": result["services"],
        },
        observations=[
            f"Streamed {result['total_rows']} CSV rows, quarantining {result['quarantined_rows']} invalid/negative latency entries.",
            "Normalized padded service names (' ingest ') cleanly into canonical lowercase groups.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
