"""Idempotent upsert merge handling late-arriving revisions and tombstones."""

from __future__ import annotations

import pandas as pd

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-024",
    "title": "Late-Arriving Revision Upsert Merge",
    "category": "data_engineering",
    "problem_statement": (
        "Merge an incoming CDC delta batch into a current-state table while rejecting "
        "stale late-arriving revisions and applying logical delete tombstones cleanly."
    ),
    "explanation": (
        "Concatenates base state and incoming revisions, orders rows deterministically by "
        "(primary_key, version_ts, seq), retains the latest winner per key, and filters "
        "out tombstones marked is_deleted=True."
    ),
    "time_complexity": "O((n + m) log(n + m)) sorting combined keys",
    "space_complexity": "O(n + m) merged working frame",
    "applications": [
        "Delta Lake / Iceberg MERGE simulation",
        "CDC replica reconciliation with retried out-of-order messages",
        "Soft-delete compaction in event-sourced state tables",
    ],
    "limitations": [
        "Requires monotonically increasing version_ts (or sequence) from the producer.",
        "Dropping tombstones permanently requires ensuring older stale writes will not replay.",
    ],
    "example_input": "4 base rows merged with 1 update, 1 stale replay, 1 insert, and 1 delete",
    "example_output": "4 active latest-state rows with stale replay ignored",
}


def merge_upsert(
    base: pd.DataFrame,
    delta: pd.DataFrame,
    key_col: str = "id",
    version_col: str = "updated_at",
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Upsert delta into base keeping the highest version_col per key."""
    combined = pd.concat(
        [base.assign(_src=0), delta.assign(_src=1)],
        ignore_index=True,
    )
    combined[version_col] = pd.to_datetime(combined[version_col], utc=True)
    combined = combined.sort_values([key_col, version_col, "_src"]).reset_index(drop=True)

    base_versions = (
        base.assign(_ts=pd.to_datetime(base[version_col], utc=True))
        .set_index(key_col)["_ts"]
        .to_dict()
    )
    stale_ignored = 0
    for _, row in delta.iterrows():
        k = row[key_col]
        ts = pd.Timestamp(row[version_col])
        if ts.tzinfo is None:
            ts = ts.tz_localize("UTC")
        if k in base_versions and ts < base_versions[k]:
            stale_ignored += 1

    latest = combined.drop_duplicates(subset=[key_col], keep="last")
    if "is_deleted" in latest.columns:
        deleted_count = int(latest["is_deleted"].fillna(False).sum())
        latest = latest[~latest["is_deleted"].fillna(False)]
    else:
        deleted_count = 0
    result = latest.drop(columns=["_src"]).sort_values(key_col).reset_index(drop=True)
    return result, {
        "final_rows": len(result),
        "stale_revisions_ignored": stale_ignored,
        "tombstones_applied": deleted_count,
    }


def run_experiment() -> dict:
    base = pd.DataFrame(
        [
            {"id": 1, "status": "open", "updated_at": "2025-01-01T10:00:00Z", "is_deleted": False},
            {"id": 2, "status": "paid", "updated_at": "2025-01-01T12:00:00Z", "is_deleted": False},
            {"id": 3, "status": "open", "updated_at": "2025-01-01T11:00:00Z", "is_deleted": False},
            {"id": 4, "status": "shipped", "updated_at": "2025-01-01T14:00:00Z", "is_deleted": False},
        ]
    )
    delta = pd.DataFrame(
        [
            {"id": 1, "status": "paid", "updated_at": "2025-01-01T15:00:00Z", "is_deleted": False},
            {"id": 2, "status": "open", "updated_at": "2025-01-01T09:00:00Z", "is_deleted": False},
            {"id": 3, "status": "cancelled", "updated_at": "2025-01-01T16:00:00Z", "is_deleted": True},
            {"id": 5, "status": "open", "updated_at": "2025-01-01T16:30:00Z", "is_deleted": False},
        ]
    )
    merged, stats = merge_upsert(base, delta)
    return build_result(
        task_id="DE-024",
        title=str(EXPERIMENT_META["title"]),
        parameters={"base_rows": len(base), "delta_rows": len(delta)},
        metrics={
            **stats,
            "final_statuses": dict(zip(merged["id"].tolist(), merged["status"].tolist(), strict=True)),
        },
        observations=[
            "Ignored stale replay for id=2 while applying newer update (id=1), insert (id=5), and delete (id=3).",
            "Operation is idempotent when re-running the same delta batch.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
