"""Unit tests for all Data Engineering experiments (DE-001 through DE-005)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from experiments.data_engineering.data_cleaning import DEFAULT_FIXTURE, clean_service_events
from experiments.data_engineering.data_transformation import transform_events
from experiments.data_engineering.dataset_analysis import correlation_pair, profile_numeric_column
from experiments.data_engineering.etl_pipeline import run_etl
from experiments.data_engineering.schema_validation import evaluate_data_contract


def test_data_cleaning_deduplicates_and_imputes() -> None:
    raw = pd.read_csv(DEFAULT_FIXTURE)
    cleaned, stats = clean_service_events(raw)
    assert stats["duplicates_removed"] == 1
    assert stats["negative_latencies_nulled"] == 1
    assert cleaned["latency_ms"].isna().sum() == 0
    assert (cleaned["latency_ms"] >= 0).all()
    assert cleaned["region"].isin(["ap-south-1", "eu-west-1", "us-east-1"]).all()


def test_data_transformation_outputs_pivot_and_flags() -> None:
    cleaned, _ = clean_service_events(pd.read_csv(DEFAULT_FIXTURE))
    df, pivot = transform_events(cleaned, sla_ms=150.0)
    assert {"is_error", "sla_breach", "bytes_per_ms", "rolling_3_latency_ms"}.issubset(df.columns)
    assert pivot.shape[0] >= 4


def test_etl_pipeline_is_idempotent(tmp_path: Path) -> None:
    m1 = run_etl(DEFAULT_FIXTURE, tmp_path / "r1")
    m2 = run_etl(DEFAULT_FIXTURE, tmp_path / "r2")
    assert m1["sha256"] == m2["sha256"]
    assert (tmp_path / "r1" / "service_summary.csv").is_file()
    assert (tmp_path / "r1" / "manifest.json").is_file()


def test_schema_validation_flags_bad_raw_and_passes_clean() -> None:
    raw = pd.read_csv(DEFAULT_FIXTURE)
    raw_card = evaluate_data_contract(raw)
    assert raw_card["checks_failed"] >= 1
    cleaned, _ = clean_service_events(raw)
    clean_card = evaluate_data_contract(cleaned)
    assert clean_card["dq_score_pct"] == 100.0


def test_dataset_analysis_profile_and_correlation() -> None:
    cleaned, _ = clean_service_events(pd.read_csv(DEFAULT_FIXTURE))
    profile = profile_numeric_column(cleaned["latency_ms"])
    assert profile["count"] == len(cleaned)
    assert profile["q3"] >= profile["median"] >= profile["q1"]
    r = correlation_pair(cleaned, "latency_ms", "retries")
    assert -1.0 <= r <= 1.0
