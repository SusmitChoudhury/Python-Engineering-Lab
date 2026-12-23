"""Attribute-Based Access Control (ABAC) allow/deny-override policy engine."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-026",
    "title": "ABAC Policy Engine",
    "category": "security_cryptography",
    "problem_statement": (
        "Evaluate fine-grained access decisions using subject, resource, action, and "
        "environment attributes under strict deny-overrides and default-deny semantics."
    ),
    "explanation": (
        "Each policy rule carries an effect ('allow' or 'deny'), an action set, and exact "
        "or callable attribute predicates. Evaluation checks all matching rules: any match "
        "with effect='deny' immediately vetoes access; otherwise an allow match grants access."
    ),
    "time_complexity": "O(P) rule evaluation for P policies",
    "space_complexity": "O(P) stored policy objects",
    "applications": [
        "Cloud IAM condition policies (tenant/MFA/IP/classification)",
        "Document ownership and clearance authorization",
        "Zero-trust API gateway policy decision points",
    ],
    "limitations": [
        "Linear scan suits dozens to hundreds of rules; large sets need indexed decision trees.",
        "No external policy-language parser (e.g., Rego/Cedar).",
    ],
    "example_input": "allow read when dept==resource.dept; deny confidential without MFA",
    "example_output": "deny overrides allow when MFA is absent",
}


@dataclass(frozen=True)
class PolicyRule:
    rule_id: str
    effect: str  # "allow" | "deny"
    actions: frozenset[str]
    condition: dict[str, Any]


def _matches(rule: PolicyRule, action: str, attrs: dict[str, Any]) -> bool:
    if "*" not in rule.actions and action not in rule.actions:
        return False
    for key, expected in rule.condition.items():
        actual = attrs.get(key)
        if callable(expected):
            if not expected(actual, attrs):
                return False
        elif actual != expected:
            return False
    return True


def evaluate_abac(
    rules: list[PolicyRule],
    *,
    subject: dict[str, Any],
    resource: dict[str, Any],
    action: str,
    env: dict[str, Any] | None = None,
) -> tuple[bool, str]:
    merged: dict[str, Any] = {}
    for k, v in subject.items():
        merged[f"sub.{k}"] = v
    for k, v in resource.items():
        merged[f"res.{k}"] = v
    for k, v in (env or {}).items():
        merged[f"env.{k}"] = v

    matched_allow: str | None = None
    for rule in rules:
        if _matches(rule, action, merged):
            if rule.effect == "deny":
                return (False, f"denied_by:{rule.rule_id}")
            if rule.effect == "allow" and matched_allow is None:
                matched_allow = rule.rule_id
    if matched_allow is not None:
        return (True, f"allowed_by:{matched_allow}")
    return (False, "default_deny")


def run_experiment() -> dict[str, Any]:
    rules = [
        PolicyRule(
            "allow-same-dept",
            "allow",
            frozenset({"read", "export"}),
            {"sub.dept": lambda val, ctx: val == ctx.get("res.dept")},
        ),
        PolicyRule(
            "deny-secret-no-mfa",
            "deny",
            frozenset({"*"}),
            {"res.classification": "secret", "env.mfa": False},
        ),
    ]
    res_ok = evaluate_abac(
        rules,
        subject={"dept": "eng"},
        resource={"dept": "eng", "classification": "secret"},
        action="read",
        env={"mfa": True},
    )
    res_no_mfa = evaluate_abac(
        rules,
        subject={"dept": "eng"},
        resource={"dept": "eng", "classification": "secret"},
        action="read",
        env={"mfa": False},
    )
    res_other_dept = evaluate_abac(
        rules,
        subject={"dept": "sales"},
        resource={"dept": "eng", "classification": "internal"},
        action="read",
        env={"mfa": True},
    )
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"rule_count": len(rules)},
        metrics={
            "same_dept_mfa": {"allowed": res_ok[0], "reason": res_ok[1]},
            "same_dept_no_mfa": {"allowed": res_no_mfa[0], "reason": res_no_mfa[1]},
            "cross_dept": {"allowed": res_other_dept[0], "reason": res_other_dept[1]},
        },
        observations=[
            "Explicit deny rule overrode the matching same-department allow rule without MFA.",
            "Cross-department request fell through to default_deny.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
