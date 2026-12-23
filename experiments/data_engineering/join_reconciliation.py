"""Multi-source key reconciliation and unmatched row audit."""

from __future__ import annotations

import pandas as pd

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-018",
    "title": "Join Reconciliation & Key Audit",
    "category": "data_engineering",
    "problem_statement": (
        "Audit key completeness and numeric value drift between an upstream source table "
        "and a downstream target table, surfacing left-only, right-only, and mismatched rows."
    ),
    "explanation": (
        "Executes a full outer merge with indicator=True on the reconciliation key, flags "
        "duplicate keys prior to joining, and compares paired metric columns within an "
        "absolute floating-point tolerance."
    ),
    "time_complexity": "O(n + m) hash merge over source n and target m",
    "space_complexity": "O(n + m) merged audit frame",
    "applications": [
        "Ledger vs payment processor settlement checks",
        "Database migration parity validation",
        "ETL source-to-warehouse row count and sum reconciliation",
    ],
    "limitations": [
        "Assumes one-to-one unique keys; duplicates are reported but must be resolved separately.",
        "Only compares numeric columns explicitly passed in value_col.",
    ],
    "example_input": "Source and target order tables with 1 missing, 1 extra, and 1 value mismatch",
    "example_output": "Exact counts of matched, left-only, right-only, and mismatched records",
}


def reconcile_sources(
    left: pd.DataFrame,
    right: pd.DataFrame,
    key_col: str,
    value_col: str,
    tol: float = 1e-6,
) -> dict[str, object]:
    """Reconcile two tables by key and numeric value column."""
    left_dups = int(left.duplicated(subset=[key_col]).sum())
    right_dups = int(right.duplicated(subset=[key_col]).sum())
    merged = left.merge(
        right,
        on=key_col,
        how="outer",
        suffixes=("_left", "_right"),
        indicator=True,
    )
    both = merged[merged["_merge"] == "both"]
    diff = (both[f"{value_col}_left"] - both[f"{value_col}_right"]).abs()
    value_mismatch = both.loc[diff > tol]
    left_only = merged.loc[merged["_merge"] == "left_only", key_col].tolist()
    right_only = merged.loc[merged["_merge"] == "right_only", key_col].tolist()
    mismatch_keys = value_mismatch[key_col].tolist()
    matched_exact = len(both) - len(mismatch_keys)
    return {
        "matched_exact": matched_exact,
        "left_only_keys": left_only,
        "right_only_keys": right_only,
        "value_mismatch_keys": mismatch_keys,
        "left_duplicates": left_dups,
        "right_duplicates": right_dups,
        "max_abs_diff": float(diff.max()) if not diff.empty else 0.0,
    }


def run_experiment() -> dict:
    src = pd.DataFrame({"txn_id": ["T1", "T2", "T3", "T4", "T5"], "amount": [10.0, 25.0, 30.0, 40.0, 55.0]})
    dst = pd.DataFrame({"txn_id": ["T1", "T2", "T3", "T4", "T6"], "amount": [10.0, 25.0, 30.5, 40.0, 12.0]})
    report = reconcile_sources(src, dst, "txn_id", "amount", tol=1e-4)
    return build_result(
        task_id="DE-018",
        title=str(EXPERIMENT_META["title"]),
        parameters={"source_rows": len(src), "target_rows": len(dst), "tol": 1e-4},
        metrics=report,
        observations=[
            "Full outer audit cleanly separated T5 (source-only), T6 (target-only), and T3 (0.50 drift).",
            "Duplicate-key counters guard against silent many-to-many join explosions.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
