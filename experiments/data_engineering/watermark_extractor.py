"""Incremental timestamp watermark extractor with tie-breaking cursor support."""

from __future__ import annotations

import pandas as pd

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-006",
    "title": "Incremental Watermark Extractor",
    "category": "data_engineering",
    "problem_statement": (
        "Extract only newly arrived or updated rows after a persisted (timestamp, id) "
        "high-watermark cursor without skipping tied timestamps or duplicating batches."
    ),
    "explanation": (
        "Compares event timestamps in UTC with a composite (updated_at, record_id) cursor "
        "so rows sharing the exact boundary timestamp are processed strictly once. Returns "
        "the extracted batch and the advanced watermark checkpoint."
    ),
    "time_complexity": "O(n log n) for deterministic batch ordering",
    "space_complexity": "O(n) for filtered batch copy",
    "applications": [
        "CDC and incremental warehouse loads",
        "Hourly API polling cursor management",
        "Replay-safe lakehouse bronze ingestion",
    ],
    "limitations": [
        "Assumes source updated_at is monotonic; late-arriving past timestamps need a lookback window.",
        "Composite tie-breaking requires a stable, totally ordered primary key.",
    ],
    "example_input": "12 timestamped events with tied boundary timestamps",
    "example_output": "Disjoint incremental batches advancing cursor to max (ts, id)",
}


def extract_since_watermark(
    df: pd.DataFrame,
    watermark_ts: str | pd.Timestamp | None = None,
    watermark_id: int = -1,
    lookback_seconds: int = 0,
) -> tuple[pd.DataFrame, dict[str, str | int | None]]:
    """Return rows strictly after the composite watermark and the next checkpoint."""
    work = df.copy()
    work["updated_at"] = pd.to_datetime(work["updated_at"], utc=True)
    work = work.sort_values(["updated_at", "record_id"]).reset_index(drop=True)
    if watermark_ts is not None:
        cutoff = pd.Timestamp(watermark_ts)
        if cutoff.tzinfo is None:
            cutoff = cutoff.tz_localize("UTC")
        if lookback_seconds > 0:
            cutoff = cutoff - pd.Timedelta(seconds=lookback_seconds)
            mask = work["updated_at"] >= cutoff
        else:
            mask = (work["updated_at"] > cutoff) | (
                (work["updated_at"] == cutoff) & (work["record_id"] > watermark_id)
            )
        work = work.loc[mask].reset_index(drop=True)
    if work.empty:
        next_wm: dict[str, str | int | None] = {
            "updated_at": str(pd.Timestamp(watermark_ts)) if watermark_ts is not None else None,
            "record_id": watermark_id,
        }
    else:
        last = work.iloc[-1]
        next_wm = {
            "updated_at": last["updated_at"].isoformat(),
            "record_id": int(last["record_id"]),
        }
    return work, next_wm


def make_sample_events() -> pd.DataFrame:
    base = pd.Timestamp("2025-01-10T00:00:00Z")
    offsets = [0, 60, 60, 120, 120, 120, 180, 240, 240, 300, 360, 420]
    return pd.DataFrame(
        {
            "record_id": list(range(1, 13)),
            "updated_at": [base + pd.Timedelta(seconds=s) for s in offsets],
            "amount": [10 * i for i in range(1, 13)],
        }
    )


def run_experiment() -> dict:
    df = make_sample_events()
    b1, wm1 = extract_since_watermark(df.iloc[:5], None)
    b2, wm2 = extract_since_watermark(df, wm1["updated_at"], int(wm1["record_id"] or -1))
    b3, wm3 = extract_since_watermark(df, wm2["updated_at"], int(wm2["record_id"] or -1))
    return build_result(
        task_id="DE-006",
        title=str(EXPERIMENT_META["title"]),
        parameters={"total_rows": len(df), "initial_slice": 5},
        metrics={
            "batch1_rows": len(b1),
            "batch2_rows": len(b2),
            "batch3_rows": len(b3),
            "combined_unique_ids": len(set(b1["record_id"]).union(b2["record_id"])),
            "final_watermark_id": wm3["record_id"],
        },
        observations=[
            f"Split {len(df)} events cleanly into {len(b1)} and {len(b2)} rows across tied timestamps.",
            f"Idempotent third poll returned {len(b3)} rows without advancing the cursor.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
