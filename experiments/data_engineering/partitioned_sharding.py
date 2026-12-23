"""Deterministic hash and date partitioned CSV shard writer."""

from __future__ import annotations

import hashlib
import tempfile
from pathlib import Path

import pandas as pd

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-013",
    "title": "Hash & Date Partitioned CSV Sharder",
    "category": "data_engineering",
    "problem_statement": (
        "Split tabular datasets into deterministic Hive-style date partitions and balanced "
        "hash buckets on disk for parallel downstream reads and partition pruning."
    ),
    "explanation": (
        "Computes stable SHA-256 hash buckets modulo num_buckets so partitioning does not "
        "depend on Python's randomized hash seed. Writes each (date, bucket) group to "
        "dt=<YYYY-MM-DD>/bucket=<k>/part.csv and records shard row counts."
    ),
    "time_complexity": "O(n) hashing and grouped CSV serialization",
    "space_complexity": "O(n) partition grouping overhead",
    "applications": [
        "Data lake Hive-style directory layout",
        "Parallel worker shard distribution",
        "Time-bounded retention deletes by date folder",
    ],
    "limitations": [
        "Small files proliferate when date cardinality times bucket count is very large.",
        "Skewed hot partition keys still cause uneven bucket sizes.",
    ],
    "example_input": "40 synthetic event rows spanning 4 dates and 4 hash buckets",
    "example_output": "Partitioned CSV shards preserving exact total row count",
}


def stable_bucket(key: object, num_buckets: int) -> int:
    digest = hashlib.sha256(str(key).encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") % num_buckets


def write_partitioned_shards(
    df: pd.DataFrame,
    out_dir: Path,
    date_col: str,
    bucket_col: str,
    num_buckets: int = 4,
) -> dict[str, int]:
    """Write Hive-style dt=/bucket= CSV shards and return relative path row counts."""
    work = df.copy()
    work["_dt"] = pd.to_datetime(work[date_col]).dt.strftime("%Y-%m-%d")
    work["_bucket"] = work[bucket_col].map(lambda val: stable_bucket(val, num_buckets))
    manifest: dict[str, int] = {}
    for (dt_val, bucket_val), group in work.groupby(["_dt", "_bucket"], sort=True):
        shard_dir = out_dir / f"dt={dt_val}" / f"bucket={bucket_val}"
        shard_dir.mkdir(parents=True, exist_ok=True)
        shard_path = shard_dir / "part.csv"
        group.drop(columns=["_dt", "_bucket"]).to_csv(shard_path, index=False)
        rel = shard_path.relative_to(out_dir).as_posix()
        manifest[rel] = len(group)
    return manifest


def make_sample_events(n: int = 40) -> pd.DataFrame:
    dates = [f"2025-02-0{(i % 4) + 1}" for i in range(n)]
    return pd.DataFrame(
        {
            "event_id": list(range(n)),
            "user_id": [f"u_{i % 13}" for i in range(n)],
            "event_date": dates,
            "value": [float((i * 7) % 100) for i in range(n)],
        }
    )


def run_experiment() -> dict:
    df = make_sample_events(40)
    with tempfile.TemporaryDirectory() as tmp:
        manifest = write_partitioned_shards(df, Path(tmp), "event_date", "user_id", num_buckets=4)
    counts = list(manifest.values())
    return build_result(
        task_id="DE-013",
        title=str(EXPERIMENT_META["title"]),
        parameters={"rows": len(df), "num_buckets": 4},
        metrics={
            "shard_count": len(manifest),
            "total_rows_written": sum(counts),
            "min_shard_rows": min(counts),
            "max_shard_rows": max(counts),
        },
        observations=[
            f"Distributed {len(df)} rows across {len(manifest)} deterministic SHA-256/date shards.",
            "Using SHA-256 guarantees identical bucket placement across Python interpreter runs.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
