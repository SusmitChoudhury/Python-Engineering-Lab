"""Multi-level SQL-style GROUP BY ROLLUP and CUBE aggregation builder."""

from __future__ import annotations

from itertools import combinations

import pandas as pd

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-026",
    "title": "Multi-Level Rollup & Cube Aggregator",
    "category": "data_engineering",
    "problem_statement": (
        "Compute hierarchical GROUP BY ROLLUP subtotals and full power-set CUBE aggregates "
        "over dimensional sales tables in a single unified summary frame."
    ),
    "explanation": (
        "ROLLUP iterates prefix subsets of the dimension hierarchy plus the grand total, "
        "while CUBE enumerates all 2^k dimension combinations. Missing grouped dimensions "
        "are labeled 'ALL' and a grouping_level column indicates subtotal granularity."
    ),
    "time_complexity": "O(n * 2^k) for CUBE over k dimensions; O(n * k) for ROLLUP",
    "space_complexity": "O(sum |G_s|) across grouping sets",
    "applications": [
        "Executive P&L financial subtotal tables",
        "Pre-aggregated OLAP cube materialization",
        "Multi-dimensional BI KPI summaries",
    ],
    "limitations": [
        "CUBE cardinality explodes exponentially with high-cardinality dimensions.",
        "Additive metrics (sum/count) roll up cleanly; distinct counts require separate passes.",
    ],
    "example_input": "8 sales rows across (region, channel, tier)",
    "example_output": "ROLLUP hierarchy table and full 8-grouping-set CUBE table",
}


def compute_rollup(
    df: pd.DataFrame,
    dims: list[str],
    metric_col: str,
) -> pd.DataFrame:
    """Compute hierarchical GROUP BY ROLLUP sums and counts."""
    frames: list[pd.DataFrame] = []
    for k in range(len(dims), -1, -1):
        subset = dims[:k]
        if subset:
            agg = df.groupby(subset, as_index=False)[metric_col].agg(total="sum", row_count="size")
        else:
            agg = pd.DataFrame({"total": [float(df[metric_col].sum())], "row_count": [len(df)]})
        for col in dims:
            if col not in agg.columns:
                agg[col] = "ALL"
        agg["grouping_level"] = len(dims) - k
        frames.append(agg[[*dims, "grouping_level", "row_count", "total"]])
    return pd.concat(frames, ignore_index=True)


def compute_cube(
    df: pd.DataFrame,
    dims: list[str],
    metric_col: str,
) -> pd.DataFrame:
    """Compute full 2^k GROUP BY CUBE sums and counts."""
    frames: list[pd.DataFrame] = []
    for r in range(len(dims), -1, -1):
        for combo in combinations(dims, r):
            subset = list(combo)
            if subset:
                agg = df.groupby(subset, as_index=False)[metric_col].agg(total="sum", row_count="size")
            else:
                agg = pd.DataFrame({"total": [float(df[metric_col].sum())], "row_count": [len(df)]})
            for col in dims:
                if col not in agg.columns:
                    agg[col] = "ALL"
            agg["grouping_dims"] = ",".join(subset) if subset else "GRAND_TOTAL"
            frames.append(agg[[*dims, "grouping_dims", "row_count", "total"]])
    return pd.concat(frames, ignore_index=True)


def run_experiment() -> dict:
    sales = pd.DataFrame(
        [
            {"region": "US", "channel": "web", "tier": "smb", "revenue": 100.0},
            {"region": "US", "channel": "web", "tier": "ent", "revenue": 300.0},
            {"region": "US", "channel": "partner", "tier": "ent", "revenue": 250.0},
            {"region": "EU", "channel": "web", "tier": "smb", "revenue": 120.0},
            {"region": "EU", "channel": "web", "tier": "ent", "revenue": 220.0},
            {"region": "EU", "channel": "partner", "tier": "smb", "revenue": 80.0},
            {"region": "AP", "channel": "web", "tier": "smb", "revenue": 90.0},
            {"region": "AP", "channel": "partner", "tier": "ent", "revenue": 190.0},
        ]
    )
    dims = ["region", "channel", "tier"]
    rollup = compute_rollup(sales, dims, "revenue")
    cube = compute_cube(sales, dims, "revenue")
    grand_total = float(rollup.loc[rollup["grouping_level"] == 3, "total"].iloc[0])
    return build_result(
        task_id="DE-026",
        title=str(EXPERIMENT_META["title"]),
        parameters={"rows": len(sales), "dims": dims},
        metrics={
            "rollup_rows": len(rollup),
            "cube_rows": len(cube),
            "cube_grouping_sets": int(cube["grouping_dims"].nunique()),
            "grand_total_revenue": grand_total,
        },
        observations=[
            f"ROLLUP produced {len(rollup)} rows across 4 hierarchy levels matching exact grand total {grand_total}.",
            f"CUBE materialized all {int(cube['grouping_dims'].nunique())} grouping combinations (2^3).",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
