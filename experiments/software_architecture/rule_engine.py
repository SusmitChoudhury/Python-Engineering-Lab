"""Forward-chaining declarative business rule engine with priority ordering."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-029",
    "title": "Forward-Chaining Rule Engine",
    "category": "software_architecture",
    "problem_statement": (
        "Separate volatile business classification rules from application code using "
        "declarative condition-action rules evaluated iteratively until a fixed point."
    ),
    "explanation": (
        "Rules carry priority integers, a predicate `when(facts)`, and an `action(facts)` "
        "mutator. Each pass fires eligible un-fired rules in priority order, capping total "
        "iterations to guard against cyclic rule loops."
    ),
    "time_complexity": "O(max_passes * rules)",
    "space_complexity": "O(facts + fired log)",
    "applications": [
        "Alert severity escalation & triage rules",
        "Pricing/discount eligibility evaluation",
        "Workflow approval routing",
    ],
    "limitations": [
        "Linear rule scanning is slower than Rete networks for thousands of simultaneous rules.",
        "Conflicting mutations require careful priority assignment.",
    ],
    "example_input": "Order facts {amount: 250, vip: True, items: 4} evaluated over 3 rules",
    "example_output": "discount=20%, free_shipping=True, tier='priority'",
}


@dataclass(frozen=True)
class Rule:
    name: str
    priority: int
    when: Callable[[dict[str, Any]], bool]
    action: Callable[[dict[str, Any]], None]


def evaluate_rules(rules: list[Rule], facts: dict[str, Any], *, max_passes: int = 10) -> list[str]:
    ordered = sorted(rules, key=lambda r: (r.priority, r.name))
    fired_names: list[str] = []
    fired_set: set[str] = set()

    for _ in range(max_passes):
        progressed = False
        for rule in ordered:
            if rule.name in fired_set:
                continue
            if rule.when(facts):
                rule.action(facts)
                fired_set.add(rule.name)
                fired_names.append(rule.name)
                progressed = True
        if not progressed:
            break
    return fired_names


def run_experiment() -> dict:
    facts: dict[str, Any] = {"amount": 250.0, "vip": True, "discount_pct": 0, "free_shipping": False}
    rules = [
        Rule("vip_discount", 1, lambda f: bool(f.get("vip")), lambda f: f.update({"discount_pct": 20})),
        Rule("free_ship_threshold", 2, lambda f: float(f.get("amount", 0)) >= 100, lambda f: f.update({"free_shipping": True})),
        Rule("priority_handling", 3, lambda f: bool(f.get("free_shipping")) and f.get("discount_pct", 0) >= 20, lambda f: f.update({"tier": "priority"})),
    ]
    fired = evaluate_rules(rules, facts)

    return build_result(
        task_id="SA-029",
        title=str(EXPERIMENT_META["title"]),
        parameters={"rules": len(rules)},
        metrics={
            "rules_fired": fired,
            "final_discount_pct": facts["discount_pct"],
            "free_shipping": facts["free_shipping"],
            "derived_tier": facts.get("tier"),
        },
        observations=[
            "Chained priority_handling fired automatically once earlier rules updated facts.",
            "Once-per-rule tracking converged to a fixed point in two passes.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
