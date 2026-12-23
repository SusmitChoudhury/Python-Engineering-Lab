"""Dataset cleaning pipeline using Pandas: trimming, case normalization, deduplication, and imputation."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-001",
    "title": "Pandas Data Cleaning Pipeline",
    "category": "data_engineering",
    "problem_statement": (
        "Standardize raw operational tabular exports by stripping whitespace, harmonizing "
        "category casing, removing duplicate events, quarantining invalid negative durations, "
        "and imputing missing numeric metrics with group medians."
    ),
    "explanation": (
        "Uses vectorized Pandas string and numeric operations rather than row-wise loops. "
        "Deduplication ignores event_id when comparing timestamp/service/status signatures "
        "to catch retried duplicate emissions. Median imputation resists latency outliers."
    ),
    "time_complexity": "O(n log n) due to deduplication/grouping",
    "space_complexity": "O(n) columnar DataFrame copy",
    "applications": [
        "Silver-layer lakehouse ingestion hygiene",
        "Pre-training feature table cleanup",
        "Automated CSV quality normalization",
    ],
    "limitations": [
        "Global median fallback is needed if an entire service group is null.",
        "Aggressive semantic deduplication requires domain-specific natural keys.",
    ],
    "example_input": "data/fixtures/service_events.csv (16 raw rows)",
    "example_output": "15 unique rows, normalized regions/services, zero null latencies",
}

DEFAULT_FIXTURE = Path(__file__).resolve().parents[2] / "data" / "fixtures" / "service_events.csv"


def clean_service_events(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    stats = {
        "raw_rows": len(df),
        "duplicates_removed": 0,
        "negative_latencies_nulled": 0,
        "null_latencies_imputed": 0,
    }
    cleaned = df.copy()
    cleaned["service"] = cleaned["service"].astype(str).str.strip().str.lower()
    cleaned["region"] = cleaned["region"].astype(str).str.strip().str.lower()
    cleaned["email"] = cleaned["email"].astype(str).str.strip().str.lower()
    cleaned["timestamp"] = pd.to_datetime(cleaned["timestamp"], utc=True, errors="coerce")
    cleaned["latency_ms"] = pd.to_numeric(cleaned["latency_ms"], errors="coerce")

    before_dedup = len(cleaned)
    cleaned = cleaned.drop_duplicates(subset=["timestamp", "service", "region", "status_code", "payload_bytes"])
    stats["duplicates_removed"] = before_dedup - len(cleaned)

    neg_mask = cleaned["latency_ms"] < 0
    stats["negative_latencies_nulled"] = int(neg_mask.sum())
    cleaned.loc[neg_mask, "latency_ms"] = pd.NA

    null_mask = cleaned["latency_ms"].isna()
    stats["null_latencies_imputed"] = int(null_mask.sum())
    global_median = float(cleaned["latency_ms"].median())
    group_medians = cleaned.groupby("service")["latency_ms"].transform("median").fillna(global_median)
    cleaned["latency_ms"] = cleaned["latency_ms"].fillna(group_medians)

    stats["clean_rows"] = len(cleaned)
    return cleaned.reset_index(drop=True), stats


def run_experiment() -> dict:
    raw = pd.read_csv(DEFAULT_FIXTURE)
    cleaned, stats = clean_service_events(raw)
    return build_result(
        task_id="DE-001",
        title=EXPERIMENT_META["title"],
        parameters={"fixture": DEFAULT_FIXTURE.name},
        metrics={
            **stats,
            "remaining_null_latencies": int(cleaned["latency_ms"].isna().sum()),
            "unique_regions": sorted(cleaned["region"].unique().tolist()),
            "median_latency_ms": round(float(cleaned["latency_ms"].median()), 2),
        },
        observations=[
            f"Removed {stats['duplicates_removed']} duplicate event and imputed {stats['null_latencies_imputed']} missing/invalid latency entries.",
            "Vectorized string normalization unified 'AP-SOUTH-1' and 'ap-south-1' into one canonical region.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
