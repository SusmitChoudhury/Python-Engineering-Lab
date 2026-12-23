"""Slowly Changing Dimension Type 2 builder with effective date ranges."""

from __future__ import annotations

import pandas as pd

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-007",
    "title": "SCD Type 2 Dimension History",
    "category": "data_engineering",
    "problem_statement": (
        "Track historical attribute changes for business entities using non-overlapping "
        "effective_from / effective_to intervals and an is_current flag."
    ),
    "explanation": (
        "Sorts snapshots by business key and change timestamp, drops consecutive no-op "
        "duplicates whose tracked attributes did not change, then assigns half-open "
        "intervals [effective_from, effective_to) with None marking active rows."
    ),
    "time_complexity": "O(n log n) sorting snapshots per business key",
    "space_complexity": "O(n) for historical versioned dimension rows",
    "applications": [
        "Customer tier and address history in data warehouses",
        "Point-in-time accurate BI joins and compliance audits",
        "Product pricing and category lineage",
    ],
    "limitations": [
        "Same-timestamp conflicting revisions need an explicit tie-breaking sequence column.",
        "Out-of-order historical backfills require rebuilding affected key timelines.",
    ],
    "example_input": "9 customer snapshots including 1 unchanged duplicate",
    "example_output": "8 non-overlapping SCD2 intervals with 3 current rows",
}


def build_scd2(
    snapshots: pd.DataFrame,
    key_col: str,
    tracked_cols: list[str],
    ts_col: str = "changed_at",
) -> pd.DataFrame:
    """Collapse consecutive unchanged snapshots and emit SCD Type 2 intervals."""
    df = snapshots.copy()
    df[ts_col] = pd.to_datetime(df[ts_col], utc=True)
    df = df.sort_values([key_col, ts_col]).reset_index(drop=True)

    keep_rows = []
    last_state: dict[object, tuple[object, ...]] = {}
    for _, row in df.iterrows():
        key = row[key_col]
        state = tuple(row[col] for col in tracked_cols)
        if last_state.get(key) != state:
            keep_rows.append(row)
            last_state[key] = state

    dedup = pd.DataFrame(keep_rows).reset_index(drop=True)
    dedup["effective_from"] = dedup[ts_col]
    dedup["effective_to"] = dedup.groupby(key_col)[ts_col].shift(-1)
    dedup["is_current"] = dedup["effective_to"].isna()
    dedup["version"] = dedup.groupby(key_col).cumcount() + 1
    dedup["surrogate_key"] = range(1, len(dedup) + 1)
    cols = ["surrogate_key", key_col, *tracked_cols, "version", "effective_from", "effective_to", "is_current"]
    return dedup[cols]


def make_sample_snapshots() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"customer_id": "C1", "tier": "free", "region": "us", "changed_at": "2025-01-01T00:00:00Z"},
            {"customer_id": "C1", "tier": "free", "region": "us", "changed_at": "2025-01-15T00:00:00Z"},
            {"customer_id": "C1", "tier": "pro", "region": "us", "changed_at": "2025-02-01T00:00:00Z"},
            {"customer_id": "C1", "tier": "pro", "region": "eu", "changed_at": "2025-03-01T00:00:00Z"},
            {"customer_id": "C2", "tier": "free", "region": "ap", "changed_at": "2025-01-05T00:00:00Z"},
            {"customer_id": "C2", "tier": "enterprise", "region": "ap", "changed_at": "2025-02-10T00:00:00Z"},
            {"customer_id": "C3", "tier": "pro", "region": "us", "changed_at": "2025-01-20T00:00:00Z"},
            {"customer_id": "C3", "tier": "free", "region": "us", "changed_at": "2025-03-05T00:00:00Z"},
            {"customer_id": "C3", "tier": "pro", "region": "eu", "changed_at": "2025-04-01T00:00:00Z"},
        ]
    )


def run_experiment() -> dict:
    raw = make_sample_snapshots()
    scd = build_scd2(raw, "customer_id", ["tier", "region"])
    return build_result(
        task_id="DE-007",
        title=str(EXPERIMENT_META["title"]),
        parameters={"raw_snapshots": len(raw), "tracked_cols": ["tier", "region"]},
        metrics={
            "scd_rows": len(scd),
            "noop_snapshots_dropped": len(raw) - len(scd),
            "current_rows": int(scd["is_current"].sum()),
            "max_version": int(scd["version"].max()),
        },
        observations=[
            f"Compressed {len(raw)} raw snapshots into {len(scd)} versioned SCD2 records.",
            f"Exactly {int(scd['is_current'].sum())} active rows match the 3 distinct customer keys.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
