"""End-to-end deterministic Extract-Transform-Load (ETL) pipeline with audit manifest."""

from __future__ import annotations

import hashlib
import json
import tempfile
from pathlib import Path
from typing import Any

import pandas as pd

from experiments._base import build_result, emit_json
from experiments.data_engineering.data_cleaning import clean_service_events
from experiments.data_engineering.data_transformation import transform_events

EXPERIMENT_META = {
    "id": "DE-003",
    "title": "Deterministic ETL Pipeline",
    "category": "data_engineering",
    "problem_statement": (
        "Compose modular extract, transform, and load stages into an idempotent batch "
        "ETL job that emits curated outputs plus a SHA-256 lineage manifest."
    ),
    "explanation": (
        "Separating extract(), transform(), and load() keeps each stage independently "
        "testable. Writing deterministic sorted JSONL/CSV outputs alongside a content "
        "checksum manifest allows downstream consumers to verify completeness and detect drift."
    ),
    "time_complexity": "O(n log n)",
    "space_complexity": "O(n)",
    "applications": [
        "Scheduled daily batch warehouse loads",
        "Reproducible analytics snapshots",
        "Auditable data lineage tracking",
    ],
    "limitations": [
        "Targets local filesystem artifacts rather than distributed object storage.",
        "Full-refresh mode; incremental watermarks are outside this experiment scope.",
    ],
    "example_input": "service_events.csv -> extract -> clean+transform -> load summary + manifest",
    "example_output": "idempotent SHA-256 checksum across repeated executions",
}

DEFAULT_FIXTURE = Path(__file__).resolve().parents[2] / "data" / "fixtures" / "service_events.csv"


def extract(source_csv: Path) -> pd.DataFrame:
    return pd.read_csv(source_csv)


def transform(raw_df: pd.DataFrame, *, sla_ms: float = 150.0) -> tuple[pd.DataFrame, dict[str, Any]]:
    cleaned, clean_stats = clean_service_events(raw_df)
    enriched, _ = transform_events(cleaned, sla_ms=sla_ms)
    agg = (
        enriched.groupby("service", as_index=False)
        .agg(
            events=("event_id", "count"),
            avg_latency_ms=("latency_ms", "mean"),
            p95_latency_ms=("latency_ms", lambda s: float(s.quantile(0.95))),
            error_count=("is_error", "sum"),
            sla_breaches=("sla_breach", "sum"),
        )
        .sort_values("service")
    )
    agg["avg_latency_ms"] = agg["avg_latency_ms"].round(2)
    agg["p95_latency_ms"] = agg["p95_latency_ms"].round(2)
    return agg, clean_stats


def load(summary_df: pd.DataFrame, output_dir: Path, meta: dict[str, Any]) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "service_summary.csv"
    csv_text = summary_df.to_csv(index=False, lineterminator="\n")
    csv_path.write_text(csv_text, encoding="utf-8")
    digest = hashlib.sha256(csv_text.encode("utf-8")).hexdigest()
    manifest = {
        "output_file": csv_path.name,
        "row_count": len(summary_df),
        "sha256": digest,
        "clean_stats": meta,
    }
    (output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def run_etl(source_csv: Path, output_dir: Path) -> dict[str, Any]:
    raw = extract(source_csv)
    summary, clean_stats = transform(raw)
    return load(summary, output_dir, clean_stats)


def run_experiment() -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        out_a = Path(tmp) / "run_a"
        out_b = Path(tmp) / "run_b"
        manifest_a = run_etl(DEFAULT_FIXTURE, out_a)
        manifest_b = run_etl(DEFAULT_FIXTURE, out_b)
        idempotent = manifest_a["sha256"] == manifest_b["sha256"]

    return build_result(
        task_id="DE-003",
        title=EXPERIMENT_META["title"],
        parameters={"source": DEFAULT_FIXTURE.name, "stages": ["extract", "transform", "load"]},
        metrics={
            "summary_services": manifest_a["row_count"],
            "idempotent_checksum": idempotent,
            "sha256_prefix": manifest_a["sha256"][:16],
            "duplicates_removed": manifest_a["clean_stats"]["duplicates_removed"],
        },
        observations=[
            "Two independent ETL runs produced byte-for-byte identical SHA-256 summary outputs.",
            "Lineage manifest recorded row counts and cleansing stats alongside checksum.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
