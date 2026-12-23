"""Unit tests for Testing & Code Quality experiments (TQ-001 through TQ-031)."""

from __future__ import annotations

import importlib
import random

import pytest
from experiments.testing_quality.boundary_matrix import boundary_points
from experiments.testing_quality.cyclomatic_complexity import analyze_source
from experiments.testing_quality.dead_code_finder import find_unused_private_helpers
from experiments.testing_quality.golden_snapshot import compare_snapshot
from experiments.testing_quality.mutation_testing import generate_mutants
from experiments.testing_quality.pairwise_testing import generate_pairwise_suite, pairwise_coverage
from experiments.testing_quality.property_shrinking import find_counterexample, shrink_list
from experiments.testing_quality.type_hint_auditor import audit_type_hints

TQ_MODULES: list[tuple[str, str]] = [
    ("property_shrinking", "TQ-001"),
    ("mutation_testing", "TQ-002"),
    ("golden_snapshot", "TQ-003"),
    ("structured_fuzzer", "TQ-004"),
    ("boundary_matrix", "TQ-005"),
    ("pairwise_testing", "TQ-006"),
    ("contract_verifier", "TQ-007"),
    ("flaky_test_analyzer", "TQ-008"),
    ("line_coverage_trace", "TQ-009"),
    ("cyclomatic_complexity", "TQ-010"),
    ("halstead_metrics", "TQ-011"),
    ("dead_code_finder", "TQ-012"),
    ("import_fan_metrics", "TQ-013"),
    ("duplicate_block_detector", "TQ-014"),
    ("docstring_auditor", "TQ-015"),
    ("type_hint_auditor", "TQ-016"),
    ("regression_gate", "TQ-017"),
    ("memory_guard", "TQ-018"),
    ("determinism_checker", "TQ-019"),
    ("spy_verifier", "TQ-020"),
    ("fixture_factory", "TQ-021"),
    ("table_driven_runner", "TQ-022"),
    ("error_clarity_audit", "TQ-023"),
    ("exception_path_probe", "TQ-024"),
    ("schema_compat_harness", "TQ-025"),
    ("cli_exit_verifier", "TQ-026"),
    ("race_detector_harness", "TQ-027"),
    ("idempotency_checker", "TQ-028"),
    ("roundtrip_verifier", "TQ-029"),
    ("perf_budget_assert", "TQ-030"),
    ("quality_scorecard", "TQ-031"),
]


@pytest.mark.parametrize("stem,tid", TQ_MODULES, ids=[s for s, _ in TQ_MODULES])
def test_testing_quality_experiment_runs(stem: str, tid: str) -> None:
    mod = importlib.import_module(f"experiments.testing_quality.{stem}")
    res = mod.run_experiment()
    assert res["status"] == "ok"
    assert res["task_id"] == tid
    assert res["metrics"]
    assert res["observations"]
    assert res["limitations"]


def test_quality_analyzers_and_generators() -> None:
    assert boundary_points(1, 10) == [0, 1, 2, 5, 9, 10, 11]
    factors = {"os": ["linux", "win"], "py": ["3.12", "3.13"], "db": ["mem", "file"]}
    suite = generate_pairwise_suite(factors)
    assert pairwise_coverage(factors, suite) == 1.0

    src = "def _unused():\n    return 1\ndef public(x: int) -> int:\n    if x > 0:\n        return x\n    return 0\n"
    assert "_unused" in find_unused_private_helpers(src)
    comp = analyze_source(src)
    assert comp["public"] >= 2
    hints = audit_type_hints(src)
    assert hints["returns_total"] == 2

    mutants = generate_mutants("def add(a, b):\n    return a + b\n")
    assert len(mutants) >= 1

    def _gen_list(r: random.Random) -> list[int]:
        return [r.randint(1, 10) for _ in range(5)]

    bad, _ = find_counterexample(_gen_list, lambda xs: sum(xs) <= 10, seed=3, trials=50)
    assert bad is not None
    shrunk, _ = shrink_list(bad, lambda xs: sum(xs) <= 10)
    assert sum(shrunk) > 10 and len(shrunk) <= len(bad)
    assert compare_snapshot("a  \nb\r\n", "a\nb\n")["matched"] is True
