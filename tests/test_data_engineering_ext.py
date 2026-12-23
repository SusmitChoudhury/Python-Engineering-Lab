"""Unit tests for extended Data Engineering experiments (DE-006 through DE-031)."""

from __future__ import annotations

import ast
import importlib
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from experiments.data_engineering.cohort_retention import (
    compute_cohort_retention,
    make_sample_activity,
)
from experiments.data_engineering.drift_psi import classify_psi, compute_psi
from experiments.data_engineering.event_reordering import reorder_events
from experiments.data_engineering.fuzzy_dedup import (
    deduplicate_entities,
    levenshtein_distance,
    normalized_similarity,
)
from experiments.data_engineering.fx_asof_join import asof_convert_to_usd
from experiments.data_engineering.histogram_binning import equi_width_bin, quantile_bin
from experiments.data_engineering.inmemory_query_engine import TableQuery
from experiments.data_engineering.join_reconciliation import reconcile_sources
from experiments.data_engineering.jsonl_compactor import compact_jsonl
from experiments.data_engineering.late_data_merge import merge_upsert
from experiments.data_engineering.lineage_tracker import LineageGraph
from experiments.data_engineering.null_profiler import make_sample_profiles, profile_nulls
from experiments.data_engineering.outlier_winsorize import winsorize_iqr, winsorize_quantile
from experiments.data_engineering.partitioned_sharding import (
    stable_bucket,
    write_partitioned_shards,
)
from experiments.data_engineering.pii_pseudonymizer import (
    mask_email,
    pseudonymize_frame,
    redact_text,
    salted_token,
)
from experiments.data_engineering.quality_gate_runner import run_quality_gates
from experiments.data_engineering.referential_integrity import audit_foreign_key
from experiments.data_engineering.rollup_cube import compute_cube, compute_rollup
from experiments.data_engineering.scd_type2 import build_scd2, make_sample_snapshots
from experiments.data_engineering.sessionization import make_sample_clicks, sessionize_events
from experiments.data_engineering.star_schema_builder import build_star_schema, make_sample_orders
from experiments.data_engineering.surrogate_keys import make_surrogate_key
from experiments.data_engineering.timeseries_resample import make_sample_series, resample_and_fill
from experiments.data_engineering.type_inference import infer_schema
from experiments.data_engineering.unit_normalization import convert_unit
from experiments.data_engineering.watermark_extractor import (
    extract_since_watermark,
    make_sample_events,
)

DE_MODULES = [
    ("DE-006", "watermark_extractor"),
    ("DE-007", "scd_type2"),
    ("DE-008", "star_schema_builder"),
    ("DE-009", "fuzzy_dedup"),
    ("DE-010", "null_profiler"),
    ("DE-011", "type_inference"),
    ("DE-012", "lineage_tracker"),
    ("DE-013", "partitioned_sharding"),
    ("DE-014", "event_reordering"),
    ("DE-015", "sessionization"),
    ("DE-016", "cohort_retention"),
    ("DE-017", "timeseries_resample"),
    ("DE-018", "join_reconciliation"),
    ("DE-019", "pii_pseudonymizer"),
    ("DE-020", "drift_psi"),
    ("DE-021", "outlier_winsorize"),
    ("DE-022", "unit_normalization"),
    ("DE-023", "fx_asof_join"),
    ("DE-024", "late_data_merge"),
    ("DE-025", "quality_gate_runner"),
    ("DE-026", "rollup_cube"),
    ("DE-027", "surrogate_keys"),
    ("DE-028", "jsonl_compactor"),
    ("DE-029", "inmemory_query_engine"),
    ("DE-030", "histogram_binning"),
    ("DE-031", "referential_integrity"),
]

META_KEYS = {
    "id",
    "title",
    "category",
    "problem_statement",
    "explanation",
    "time_complexity",
    "space_complexity",
    "applications",
    "limitations",
    "example_input",
    "example_output",
}


@pytest.mark.parametrize(("task_id", "stem"), DE_MODULES)
def test_de_module_contract_and_run_experiment(task_id: str, stem: str) -> None:
    path = Path("experiments/data_engineering") / f"{stem}.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    meta_node = next(
        stmt.value
        for stmt in tree.body
        if isinstance(stmt, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "EXPERIMENT_META" for t in stmt.targets)
    )
    meta = ast.literal_eval(meta_node)
    assert set(meta.keys()) == META_KEYS
    assert meta["id"] == task_id
    assert meta["category"] == "data_engineering"

    mod = importlib.import_module(f"experiments.data_engineering.{stem}")
    res = mod.run_experiment()
    assert res["status"] == "ok"
    assert res["task_id"] == task_id


def test_watermark_extractor_tie_breaking_and_idempotence() -> None:
    df = make_sample_events()
    b1, wm1 = extract_since_watermark(df.iloc[:5], None)
    b2, wm2 = extract_since_watermark(df, wm1["updated_at"], int(wm1["record_id"] or -1))
    b3, _ = extract_since_watermark(df, wm2["updated_at"], int(wm2["record_id"] or -1))
    assert len(b1) == 5
    assert len(b2) == 7
    assert b3.empty
    assert set(b1["record_id"]).isdisjoint(set(b2["record_id"]))


def test_scd_type2_drops_noops_and_keeps_one_current_per_key() -> None:
    raw = make_sample_snapshots()
    scd = build_scd2(raw, "customer_id", ["tier", "region"])
    assert len(scd) == len(raw) - 1
    assert int(scd["is_current"].sum()) == raw["customer_id"].nunique()
    assert scd.groupby("customer_id")["is_current"].sum().eq(1).all()


def test_star_schema_builder_preserves_totals_and_fks() -> None:
    orders = make_sample_orders()
    star = build_star_schema(orders)
    expected_rev = float((orders["qty"] * orders["unit_price"]).sum())
    assert float(star["fact_sales"]["revenue"].sum()) == expected_rev
    assert star["fact_sales"]["customer_sk"].isin(star["dim_customer"]["customer_sk"]).all()
    assert star["fact_sales"]["product_sk"].isin(star["dim_product"]["product_sk"]).all()


def test_fuzzy_dedup_edit_distance_and_clusters() -> None:
    assert levenshtein_distance("kitten", "sitting") == 3
    assert normalized_similarity("Acme Inc.", "acme inc") == 1.0
    clusters = deduplicate_entities(["Acme Corp", "acme corp.", "Acme Cor", "Beta Labs"], threshold=0.8)
    assert len(clusters) == 2
    assert len(clusters[0]) == 3


def test_null_profiler_counts_and_patterns() -> None:
    df = make_sample_profiles()
    profile = profile_nulls(df)
    assert profile["row_count"] == 10
    assert profile["columns"]["user_id"]["completeness_pct"] == 100.0
    assert sum(p["row_count"] for p in profile["patterns"]) == 10


def test_type_inference_lattice_and_promotion() -> None:
    records = [
        {"b": "true", "n": "1", "f": "2", "t": "2025-01-01T00:00:00Z", "m": "1", "e": None},
        {"b": "no", "n": "2", "f": "3.5", "t": "2025-01-02T00:00:00Z", "m": "abc", "e": ""},
    ]
    schema = infer_schema(records)
    assert schema["b"]["dtype"] == "boolean"
    assert schema["n"]["dtype"] == "integer"
    assert schema["f"]["dtype"] == "float"
    assert schema["t"]["dtype"] == "timestamp"
    assert schema["m"]["dtype"] == "string"
    assert schema["e"]["dtype"] == "empty"


def test_lineage_tracker_toposort_and_cycle_rejection() -> None:
    g = LineageGraph()
    g.add_edge("a", "b")
    g.add_edge("b", "c")
    assert g.topological_order() == ["a", "b", "c"]
    assert g.upstream("c") == ["a", "b"]
    assert g.downstream("a") == ["b", "c"]
    g.add_edge("c", "a")
    with pytest.raises(ValueError, match="Cycle"):
        g.topological_order()


def test_partitioned_sharding_deterministic_and_complete(tmp_path: Path) -> None:
    df = pd.DataFrame({"event_date": ["2025-01-01"] * 10, "user_id": [f"u{i}" for i in range(10)]})
    assert stable_bucket("u1", 4) == stable_bucket("u1", 4)
    manifest = write_partitioned_shards(df, tmp_path, "event_date", "user_id", num_buckets=4)
    assert sum(manifest.values()) == 10
    assert all((tmp_path / rel).is_file() for rel in manifest)


def test_event_reordering_monotonic_and_late_routing() -> None:
    emitted, late = reorder_events([(5, "a"), (4, "b"), (1, "old"), (6, "c")], allowed_lateness=2)
    ts = [t for t, _ in emitted]
    assert ts == sorted(ts)
    assert late == [(1, "old")]


def test_sessionization_respects_boundary_gap() -> None:
    clicks = make_sample_clicks()
    _, summary = sessionize_events(clicks, gap_minutes=30.0)
    assert len(summary) == 5
    assert int(summary["event_count"].sum()) == len(clicks)


def test_cohort_retention_m0_and_bounds() -> None:
    matrix = compute_cohort_retention(make_sample_activity())
    assert (matrix[0] == 1.0).all()
    assert ((matrix >= 0.0) & (matrix <= 1.0)).all().all()


def test_timeseries_resample_bounds_ffill() -> None:
    grid = resample_and_fill(make_sample_series(), freq="1min", ffill_limit=2)
    assert len(grid) == 12
    assert int(grid["is_filled"].sum()) == 4
    assert int(grid["value"].isna().sum()) == 1


def test_join_reconciliation_detects_all_diff_types() -> None:
    left = pd.DataFrame({"k": [1, 2, 3], "v": [10.0, 20.0, 30.0]})
    right = pd.DataFrame({"k": [1, 2, 4], "v": [10.0, 25.0, 40.0]})
    rep = reconcile_sources(left, right, "k", "v", tol=1e-6)
    assert rep["matched_exact"] == 1
    assert rep["left_only_keys"] == [3]
    assert rep["right_only_keys"] == [4]
    assert rep["value_mismatch_keys"] == [2]


def test_pii_pseudonymizer_salts_and_redacts() -> None:
    assert salted_token("A@b.com", "k1") == salted_token("a@b.com", "k1")
    assert salted_token("a@b.com", "k1") != salted_token("a@b.com", "k2")
    assert mask_email("alice@example.com") == "a***@example.com"
    assert redact_text("Ping alice@example.com or 555-123-4567") == "Ping [EMAIL] or [PHONE]"
    df = pd.DataFrame([{"email": "a@b.com", "phone": "555-123-4567", "notes": "a@b.com"}])
    out = pseudonymize_frame(df, "salt")
    assert "email" not in out.columns


def test_drift_psi_zero_for_identical_and_high_for_shift() -> None:
    rng = np.random.default_rng(3)
    base = rng.normal(0.0, 1.0, 500)
    assert compute_psi(base, base) == pytest.approx(0.0, abs=1e-8)
    assert classify_psi(compute_psi(base, rng.normal(2.0, 1.0, 500))) == "major_drift"


def test_outlier_winsorize_clips_tails_and_preserves_length() -> None:
    arr = np.array([-500.0, 1.0, 2.0, 3.0, 4.0, 5.0, 500.0])
    q_arr, _ = winsorize_quantile(arr, 0.1, 0.9)
    i_arr, i_stats = winsorize_iqr(arr, 1.5)
    assert len(q_arr) == len(i_arr) == len(arr)
    assert i_stats["low_clipped"] == 1 and i_stats["high_clipped"] == 1


def test_unit_normalization_conversions_and_dimension_guard() -> None:
    assert convert_unit(1.0, "km", "m") == pytest.approx(1000.0)
    assert convert_unit(1.0, "MiB", "KiB") == pytest.approx(1024.0)
    assert convert_unit(2.0, "hr", "min") == pytest.approx(120.0)
    with pytest.raises(ValueError, match="Incompatible dimensions"):
        convert_unit(1.0, "kg", "m")


def test_fx_asof_join_prevents_future_leakage() -> None:
    orders = pd.DataFrame([{"order_id": 1, "currency": "EUR", "amount": 100.0, "order_ts": "2025-01-01T12:00:00Z"}])
    rates = pd.DataFrame(
        [
            {"currency": "EUR", "usd_rate": 1.05, "quote_ts": "2025-01-01T10:00:00Z"},
            {"currency": "EUR", "usd_rate": 1.50, "quote_ts": "2025-01-01T14:00:00Z"},
        ]
    )
    res = asof_convert_to_usd(orders, rates)
    assert float(res.loc[0, "amount_usd"]) == pytest.approx(105.0)


def test_late_data_merge_ignores_stale_and_applies_tombstone() -> None:
    base = pd.DataFrame(
        [
            {"id": 1, "val": "new", "updated_at": "2025-01-02T00:00:00Z", "is_deleted": False},
            {"id": 2, "val": "keep", "updated_at": "2025-01-01T00:00:00Z", "is_deleted": False},
        ]
    )
    delta = pd.DataFrame(
        [
            {"id": 1, "val": "stale", "updated_at": "2025-01-01T00:00:00Z", "is_deleted": False},
            {"id": 2, "val": "gone", "updated_at": "2025-01-03T00:00:00Z", "is_deleted": True},
        ]
    )
    out, stats = merge_upsert(base, delta)
    assert list(out["id"]) == [1]
    assert out.loc[0, "val"] == "new"
    assert stats["stale_revisions_ignored"] == 1
    assert stats["tombstones_applied"] == 1


def test_quality_gate_runner_distinguishes_warn_and_error() -> None:
    df = pd.DataFrame({"id": [1, 1], "x": [1.0, 2.0]})
    rules = [
        {"name": "dup_pk", "kind": "unique_key", "column": "id", "severity": "error"},
        {"name": "min_rows_warn", "kind": "min_rows", "threshold": 10, "severity": "warn"},
    ]
    rep = run_quality_gates(df, rules)
    assert rep["gate_passed"] is False
    assert rep["errors"] == 1
    assert rep["warnings"] == 1


def test_rollup_cube_totals_and_grouping_sets() -> None:
    df = pd.DataFrame({"a": ["x", "x", "y"], "b": ["m", "n", "m"], "v": [1.0, 2.0, 3.0]})
    rollup = compute_rollup(df, ["a", "b"], "v")
    cube = compute_cube(df, ["a", "b"], "v")
    assert float(rollup.loc[rollup["grouping_level"] == 2, "total"].iloc[0]) == 6.0
    assert cube["grouping_dims"].nunique() == 4


def test_surrogate_keys_delimiter_and_null_safe() -> None:
    assert make_surrogate_key("a|b", "c") != make_surrogate_key("a", "b|c")
    assert make_surrogate_key("Acme", None) == make_surrogate_key(" acme ", None)
    assert make_surrogate_key("Acme", None) != make_surrogate_key("Acme", "None")


def test_jsonl_compactor_deduplicates_and_skips_corrupt(tmp_path: Path) -> None:
    src = tmp_path / "in.jsonl"
    dst = tmp_path / "out.jsonl"
    src.write_text(
        '{"id":"1","ts":"2025-01-01T00:00:00Z","v":1}\n'
        "bad-json\n"
        '{"id":"1","ts":"2025-01-02T00:00:00Z","v":2}\n',
        encoding="utf-8",
    )
    stats = compact_jsonl(src, dst)
    assert stats["malformed_skipped"] == 1
    assert stats["unique_written"] == 1
    assert '"v":2' in dst.read_text(encoding="utf-8")


def test_inmemory_query_engine_pipeline() -> None:
    rows = [{"g": "a", "x": 10}, {"g": "a", "x": 20}, {"g": "b", "x": 5}]
    out = (
        TableQuery(rows)
        .where(lambda r: r["x"] >= 10)
        .group_by(["g"], {"s": ("x", "sum"), "m": ("x", "avg")})
        .select(["g", "s", "m"])
        .rows
    )
    assert out == [{"g": "a", "s": 30.0, "m": 15.0}]


def test_histogram_binning_conserves_total_counts() -> None:
    rng = np.random.default_rng(5)
    vals = rng.lognormal(size=200)
    ew, _ = equi_width_bin(vals, 5)
    qt, _ = quantile_bin(vals, 5)
    assert int(ew.sum()) == int(qt.sum()) == 200
    assert int(qt.max() - qt.min()) <= int(ew.max() - ew.min())


def test_referential_integrity_flags_orphans_and_duplicate_parent() -> None:
    parent = pd.DataFrame({"pk": ["A", "A", "B"]})
    child = pd.DataFrame({"fk": ["A", "C", None]})
    res = audit_foreign_key(child, "fk", parent, "pk", allow_null=False)
    assert res["passed"] is False
    assert res["parent_duplicate_pks"] == 1
    assert res["orphan_keys"] == ["C"]
    assert res["null_fk_rows"] == 1
