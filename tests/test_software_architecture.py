"""Unit tests for Software Architecture & Patterns experiments (SA-001 through SA-031)."""

from __future__ import annotations

import importlib

import pytest
from experiments.software_architecture.api_compat_checker import check_compatibility
from experiments.software_architecture.audit_trail_logger import AuditChain, AuditEntry
from experiments.software_architecture.builder_pattern import ConfigBuilder
from experiments.software_architecture.command_undo_redo import (
    AppendText,
    CommandHistory,
    TextBuffer,
)
from experiments.software_architecture.config_precedence import resolve_config
from experiments.software_architecture.dep_cycle_audit import find_dependency_cycles
from experiments.software_architecture.feature_flags import FeatureRule, is_enabled
from experiments.software_architecture.nfa_regex_matcher import nfa_fullmatch
from experiments.software_architecture.semver_resolver import SemVer, resolve_highest
from experiments.software_architecture.state_machine import (
    InvalidTransitionError,
    OrderFSM,
    OrderState,
)
from experiments.software_architecture.visitor_ast_eval import SafeEvaluator

SA_MODULES: list[tuple[str, str]] = [
    ("strategy_registry", "SA-001"),
    ("abstract_factory", "SA-002"),
    ("builder_pattern", "SA-003"),
    ("pubsub_event_bus", "SA-004"),
    ("command_undo_redo", "SA-005"),
    ("middleware_chain", "SA-006"),
    ("pipeline_composer", "SA-007"),
    ("adapter_facade", "SA-008"),
    ("repository_pattern", "SA-009"),
    ("unit_of_work", "SA-010"),
    ("specification_pattern", "SA-011"),
    ("state_machine", "SA-012"),
    ("visitor_ast_eval", "SA-013"),
    ("di_container", "SA-014"),
    ("plugin_registry", "SA-015"),
    ("cqrs_split", "SA-016"),
    ("event_sourcing", "SA-017"),
    ("outbox_pattern", "SA-018"),
    ("saga_coordinator", "SA-019"),
    ("value_objects", "SA-020"),
    ("domain_errors", "SA-021"),
    ("hexagonal_ports", "SA-022"),
    ("feature_flags", "SA-023"),
    ("semver_resolver", "SA-024"),
    ("dep_cycle_audit", "SA-025"),
    ("coupling_cohesion", "SA-026"),
    ("api_compat_checker", "SA-027"),
    ("nfa_regex_matcher", "SA-028"),
    ("rule_engine", "SA-029"),
    ("config_precedence", "SA-030"),
    ("audit_trail_logger", "SA-031"),
]


@pytest.mark.parametrize("stem,tid", SA_MODULES, ids=[s for s, _ in SA_MODULES])
def test_software_architecture_experiment_runs(stem: str, tid: str) -> None:
    mod = importlib.import_module(f"experiments.software_architecture.{stem}")
    res = mod.run_experiment()
    assert res["status"] == "ok"
    assert res["task_id"] == tid
    assert res["metrics"]
    assert res["observations"]
    assert res["limitations"]


def test_patterns_fsm_command_builder_and_visitor() -> None:
    cfg = ConfigBuilder("api").host("localhost").port(8080).retries(2).build()
    assert cfg.port == 8080

    buf = TextBuffer()
    hist = CommandHistory()
    hist.execute(AppendText(buf, "py"))
    hist.execute(AppendText(buf, "lab"))
    assert buf.content == "pylab"
    hist.undo()
    assert buf.content == "py"
    hist.redo()
    assert buf.content == "pylab"

    fsm = OrderFSM()
    fsm.send("pay")
    assert fsm.state == OrderState.PAID
    with pytest.raises(InvalidTransitionError):
        fsm.send("pay")

    assert SafeEvaluator().evaluate("2 + 3 * 4") == 14


def test_governance_semver_cycles_compat_nfa_and_audit() -> None:
    assert resolve_highest(["1.2.0", "1.9.1", "2.0.0"], "^1.2.0") == "1.9.1"
    assert SemVer.parse("1.0.0-alpha.1") < SemVer.parse("1.0.0")
    assert find_dependency_cycles({"a": ["b"], "b": ["a"]}) != []
    assert nfa_fullmatch("a+b*c", "aaabbc") is True
    assert nfa_fullmatch("a+b*c", "bbbc") is False

    res = resolve_config([("default", {"k": 1}), ("cli", {"k": None})])
    assert res.values["k"] == 1 and res.sources["k"] == "default"

    compat = check_compatibility({"a": {"type": "string", "required": True}}, {})
    assert compat["backward_compatible"] is False

    rule = FeatureRule(key="f", enabled=True, rollout_pct=0, allowlist=frozenset({"vip"}))
    assert is_enabled(rule, "vip") is True

    chain = AuditChain()
    chain.append("u", "init")
    chain.append("u", "step")
    assert chain.verify() == (True, None)
    e0 = chain.entries[0]
    chain.entries[0] = AuditEntry(seq=e0.seq, actor="evil", action=e0.action, prev_hash=e0.prev_hash, entry_hash=e0.entry_hash)
    assert chain.verify() == (False, 0)
