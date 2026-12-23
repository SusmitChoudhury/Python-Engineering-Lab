"""Column null pattern profiler and completeness matrix generator."""

from __future__ import annotations

import pandas as pd

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-010",
    "title": "Null Pattern & Completeness Profiler",
    "category": "data_engineering",
    "problem_statement": (
        "Quantify per-column completeness, detect co-occurring missingness patterns across "
        "rows, and identify empty or sparse attributes before ingestion or modeling."
    ),
    "explanation": (
        "Builds a boolean null indicator matrix, computes column null percentages, and "
        "aggregates unique row-level missingness bitmasks to surface correlated upstream "
        "extraction failures (for example optional blocks missing together)."
    ),
    "time_complexity": "O(n * c) over rows n and columns c",
    "space_complexity": "O(n * c) boolean mask copy",
    "applications": [
        "Exploratory data quality audits",
        "Detecting correlated upstream ETL drop-outs",
        "Feature selection sparsity screening",
    ],
    "limitations": [
        "Treats sentinel strings like 'N/A' or '' as non-null unless pre-normalized.",
        "Pattern cardinality grows exponentially if many independent columns are sparse.",
    ],
    "example_input": "10 customer profile rows across 5 columns",
    "example_output": "Per-column completeness rates and top missingness row patterns",
}


def profile_nulls(df: pd.DataFrame) -> dict[str, object]:
    """Return column completeness stats and aggregated missingness patterns."""
    n_rows = len(df)
    null_mask = df.isna()
    col_stats: dict[str, dict[str, float | int]] = {}
    for col in df.columns:
        null_count = int(null_mask[col].sum())
        completeness = 1.0 if n_rows == 0 else (n_rows - null_count) / n_rows
        col_stats[str(col)] = {
            "null_count": null_count,
            "null_rate": round(1.0 - completeness, 4),
            "completeness_pct": round(completeness * 100.0, 2),
        }

    pattern_counts: dict[str, int] = {}
    for row_vals in null_mask.itertuples(index=False, name=None):
        missing_cols = [str(col) for col, is_null in zip(df.columns, row_vals, strict=True) if is_null]
        key = ",".join(missing_cols) if missing_cols else "<COMPLETE>"
        pattern_counts[key] = pattern_counts.get(key, 0) + 1

    ranked = sorted(pattern_counts.items(), key=lambda kv: (-kv[1], kv[0]))
    overall_cells = max(n_rows * len(df.columns), 1)
    overall_nulls = int(null_mask.to_numpy().sum())
    return {
        "row_count": n_rows,
        "column_count": len(df.columns),
        "overall_completeness_pct": round((overall_cells - overall_nulls) / overall_cells * 100.0, 2),
        "columns": col_stats,
        "patterns": [{"missing_columns": k, "row_count": v} for k, v in ranked],
    }


def make_sample_profiles() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "user_id": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
            "email": ["a@x", "b@x", "c@x", None, "e@x", "f@x", "g@x", "h@x", "i@x", "j@x"],
            "phone": ["111", None, "333", None, None, "666", None, "888", "999", "000"],
            "city": ["NYC", None, "SF", None, None, "LA", "CHI", "BOS", "SEA", "AUS"],
            "age": [25, 31, 44, 29, 51, None, 37, 22, 40, 33],
        }
    )


def run_experiment() -> dict:
    df = make_sample_profiles()
    profile = profile_nulls(df)
    patterns = profile["patterns"]
    assert isinstance(patterns, list)
    return build_result(
        task_id="DE-010",
        title=str(EXPERIMENT_META["title"]),
        parameters={"rows": len(df), "columns": list(df.columns)},
        metrics={
            "overall_completeness_pct": profile["overall_completeness_pct"],
            "distinct_null_patterns": len(patterns),
            "complete_rows": next((p["row_count"] for p in patterns if p["missing_columns"] == "<COMPLETE>"), 0),
            "columns": profile["columns"],
        },
        observations=[
            f"Identified {len(patterns)} distinct missingness signatures across {len(df)} rows.",
            "Co-occurring phone+city nulls immediately highlight optional contact block gaps.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
