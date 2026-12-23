"""Monthly user cohort retention matrix calculator."""

from __future__ import annotations

import pandas as pd

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-016",
    "title": "Monthly Cohort Retention Matrix",
    "category": "data_engineering",
    "problem_statement": (
        "Compute the fraction of each acquisition-month cohort remaining active at "
        "subsequent month offsets (M0, M1, M2, ...)."
    ),
    "explanation": (
        "Maps each user's earliest activity date to a cohort_month period, calculates "
        "integer month offsets (activity - cohort), deduplicates active users per "
        "(cohort_month, offset), pivots counts, and divides each row by its M0 size."
    ),
    "time_complexity": "O(n log n) for grouping and pivoting cohort counts",
    "space_complexity": "O(C * M) for C cohorts and M elapsed months",
    "applications": [
        "SaaS subscription and product stickiness dashboards",
        "Experiment impact tracking over customer lifecycle",
        "Early churn detection across acquisition channels",
    ],
    "limitations": [
        "Calendar month cohorts slightly distort exact 30-day windows for late-month signups.",
        "Assumes activity logs contain no missing historical months.",
    ],
    "example_input": "Activity events for 3 monthly cohorts over 4 months",
    "example_output": "Normalized retention matrix with M0 = 1.0 for every cohort",
}


def compute_cohort_retention(
    events: pd.DataFrame,
    user_col: str = "user_id",
    date_col: str = "event_date",
) -> pd.DataFrame:
    """Return retention ratios indexed by cohort_month and month_offset columns."""
    df = events[[user_col, date_col]].copy()
    df["activity_period"] = pd.to_datetime(df[date_col]).dt.to_period("M")
    df["cohort_period"] = df.groupby(user_col)["activity_period"].transform("min")
    df["month_offset"] = (df["activity_period"].dt.year - df["cohort_period"].dt.year) * 12 + (
        df["activity_period"].dt.month - df["cohort_period"].dt.month
    )
    counts = (
        df.groupby(["cohort_period", "month_offset"])[user_col]
        .nunique()
        .unstack(fill_value=0)
        .sort_index()
    )
    counts.index = counts.index.astype(str)
    sizes = counts[0].replace(0, 1)
    return counts.div(sizes, axis=0).round(4)


def make_sample_activity() -> pd.DataFrame:
    rows = [
        ("u1", "2025-01-05"), ("u1", "2025-02-02"), ("u1", "2025-03-10"), ("u1", "2025-04-04"),
        ("u2", "2025-01-12"), ("u2", "2025-02-18"),
        ("u3", "2025-01-20"), ("u3", "2025-03-01"),
        ("u4", "2025-01-25"),
        ("u5", "2025-02-03"), ("u5", "2025-03-05"), ("u5", "2025-04-09"),
        ("u6", "2025-02-14"), ("u6", "2025-03-19"),
        ("u7", "2025-02-22"),
        ("u8", "2025-03-02"), ("u8", "2025-04-11"),
        ("u9", "2025-03-17"),
    ]
    return pd.DataFrame(rows, columns=["user_id", "event_date"])


def run_experiment() -> dict:
    activity = make_sample_activity()
    matrix = compute_cohort_retention(activity)
    return build_result(
        task_id="DE-016",
        title=str(EXPERIMENT_META["title"]),
        parameters={"activity_rows": len(activity)},
        metrics={
            "cohort_count": len(matrix),
            "max_offset_months": int(max(matrix.columns)),
            "m0_all_one": bool((matrix[0] == 1.0).all()),
            "jan_m1_retention": float(matrix.loc["2025-01", 1]),
        },
        observations=[
            f"Built {matrix.shape[0]}x{matrix.shape[1]} monthly retention matrix from {len(activity)} activity rows.",
            "Every cohort retains exactly 1.0 at month offset M0.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
