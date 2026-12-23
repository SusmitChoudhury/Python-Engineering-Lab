"""Inactivity-gap user sessionization windowing in Pandas."""

from __future__ import annotations

import pandas as pd

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-015",
    "title": "Inactivity-Gap User Sessionization",
    "category": "data_engineering",
    "problem_statement": (
        "Group clickstream events per user into distinct browsing sessions whenever the "
        "inactivity gap between consecutive events exceeds a configurable timeout."
    ),
    "explanation": (
        "Sorts events by (user_id, event_time), computes vectorized per-user time deltas "
        "via groupby().diff(), flags new sessions where delta is NaT or > gap_minutes, "
        "and applies cumsum() to mint session identifiers and durations."
    ),
    "time_complexity": "O(n log n) sorting clickstream events",
    "space_complexity": "O(n) for annotated event and session summary tables",
    "applications": [
        "Web and mobile analytics engagement metrics",
        "Conversion funnel attribution windows",
        "Bot burst and anomaly session profiling",
    ],
    "limitations": [
        "Does not cap infinitely active sessions with a maximum wall-clock duration.",
        "Requires accurate client/server UTC timestamps to avoid negative gaps.",
    ],
    "example_input": "10 clickstream events across 2 users with 30-minute timeout",
    "example_output": "5 sessions with event counts and durations",
}


def sessionize_events(
    df: pd.DataFrame,
    user_col: str = "user_id",
    ts_col: str = "event_time",
    gap_minutes: float = 30.0,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Assign session_id labels and return both event-level and session-level frames."""
    work = df.copy()
    work[ts_col] = pd.to_datetime(work[ts_col], utc=True)
    work = work.sort_values([user_col, ts_col]).reset_index(drop=True)
    gap = work.groupby(user_col)[ts_col].diff()
    new_session = gap.isna() | (gap > pd.Timedelta(minutes=gap_minutes))
    work["session_num"] = new_session.groupby(work[user_col]).cumsum().astype(int)
    work["session_id"] = work[user_col].astype(str) + "_s" + work["session_num"].astype(str)

    summary = (
        work.groupby(["session_id", user_col], as_index=False)
        .agg(
            start_time=(ts_col, "min"),
            end_time=(ts_col, "max"),
            event_count=(ts_col, "size"),
        )
    )
    summary["duration_min"] = (
        (summary["end_time"] - summary["start_time"]).dt.total_seconds() / 60.0
    ).round(2)
    return work, summary


def make_sample_clicks() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"user_id": "u1", "event_time": "2025-01-01T10:00:00Z"},
            {"user_id": "u1", "event_time": "2025-01-01T10:12:00Z"},
            {"user_id": "u1", "event_time": "2025-01-01T10:25:00Z"},
            {"user_id": "u1", "event_time": "2025-01-01T11:10:00Z"},
            {"user_id": "u1", "event_time": "2025-01-01T11:18:00Z"},
            {"user_id": "u1", "event_time": "2025-01-01T14:00:00Z"},
            {"user_id": "u2", "event_time": "2025-01-01T09:00:00Z"},
            {"user_id": "u2", "event_time": "2025-01-01T09:30:00Z"},
            {"user_id": "u2", "event_time": "2025-01-01T10:05:00Z"},
            {"user_id": "u2", "event_time": "2025-01-01T10:15:00Z"},
        ]
    )


def run_experiment() -> dict:
    clicks = make_sample_clicks()
    events, summary = sessionize_events(clicks, gap_minutes=30.0)
    return build_result(
        task_id="DE-015",
        title=str(EXPERIMENT_META["title"]),
        parameters={"events": len(clicks), "gap_minutes": 30.0},
        metrics={
            "session_count": len(summary),
            "avg_events_per_session": round(float(summary["event_count"].mean()), 2),
            "max_duration_min": float(summary["duration_min"].max()),
            "annotated_events": len(events),
        },
        observations=[
            f"Segmented {len(clicks)} events into {len(summary)} sessions with boundary gaps treated strictly (> 30m).",
            "Vectorized groupby diff and cumsum avoided Python event iteration.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
