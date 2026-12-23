"""Pandas time-series resampling and gap forward-fill pipeline."""

from __future__ import annotations

import pandas as pd

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-017",
    "title": "Time-Series Resampling & Forward Fill",
    "category": "data_engineering",
    "problem_statement": (
        "Align irregularly spaced sensor or market observations onto a uniform time grid, "
        "aggregating bursts while forward-filling short missing intervals."
    ),
    "explanation": (
        "Indexes observations by UTC timestamp, resamples to a regular frequency using mean "
        "aggregation, tracks which bins were genuinely missing, and applies bounded "
        "forward-fill (ffill with limit) so stale outages stay explicitly flagged."
    ),
    "time_complexity": "O(n + T) for n observations and T target grid bins",
    "space_complexity": "O(T) dense resampled series",
    "applications": [
        "IoT metric alignment before anomaly detection",
        "Financial bar construction from tick feeds",
        "Regularizing telemetry series for forecasting models",
    ],
    "limitations": [
        "Forward-fill biases variance downward during sustained flat outages.",
        "Mean resampling discards intra-bin extrema unless min/max are also retained.",
    ],
    "example_input": "Irregular 1-minute readings spanning 12 minutes with gaps",
    "example_output": "Uniform 1-minute frame with imputed count and gap flags",
}


def resample_and_fill(
    df: pd.DataFrame,
    ts_col: str = "timestamp",
    value_col: str = "value",
    freq: str = "1min",
    ffill_limit: int = 2,
) -> pd.DataFrame:
    """Resample series onto uniform grid and forward-fill gaps up to ffill_limit."""
    work = df.copy()
    work[ts_col] = pd.to_datetime(work[ts_col], utc=True)
    grid = work.set_index(ts_col).sort_index()[[value_col]].resample(freq).mean()
    grid["was_gap"] = grid[value_col].isna()
    grid[value_col] = grid[value_col].ffill(limit=ffill_limit)
    grid["is_filled"] = grid["was_gap"] & grid[value_col].notna()
    return grid.reset_index()


def make_sample_series() -> pd.DataFrame:
    base = pd.Timestamp("2025-05-01T00:00:00Z")
    offsets_vals = [
        (0, 20.0),
        (0.5, 22.0),
        (1, 23.0),
        (3, 25.0),
        (7, 30.0),
        (8, 31.0),
        (10, 28.0),
        (11, 27.0),
    ]
    return pd.DataFrame(
        {
            "timestamp": [base + pd.Timedelta(minutes=m) for m, _ in offsets_vals],
            "value": [v for _, v in offsets_vals],
        }
    )


def run_experiment() -> dict:
    raw = make_sample_series()
    res = resample_and_fill(raw, freq="1min", ffill_limit=2)
    return build_result(
        task_id="DE-017",
        title=str(EXPERIMENT_META["title"]),
        parameters={"input_rows": len(raw), "freq": "1min", "ffill_limit": 2},
        metrics={
            "grid_rows": len(res),
            "observed_bins": int((~res["was_gap"]).sum()),
            "filled_gaps": int(res["is_filled"].sum()),
            "remaining_nulls": int(res["value"].isna().sum()),
        },
        observations=[
            f"Aligned {len(raw)} irregular ticks onto {len(res)} uniform 1-minute bins.",
            f"Bounded ffill(limit=2) filled {int(res['is_filled'].sum())} gaps while leaving long outages explicit.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
