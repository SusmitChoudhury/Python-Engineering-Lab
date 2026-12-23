"""Deterministic percentage-rollout and user-allowlist feature flag evaluator."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-023",
    "title": "Deterministic Feature Flag Evaluator",
    "category": "software_architecture",
    "problem_statement": (
        "Evaluate progressive percentage rollouts consistently across requests without "
        "sticky sessions by hashing (flag_key, user_id) into a 0..99 bucket."
    ),
    "explanation": (
        "SHA-256 maps (flag_key + ':' + user_id) deterministically into bucket 0..99. "
        "Allowlists override percentages first, kill switches override everything, and "
        "increasing rollout_pct monotonically preserves all previously enabled users."
    ),
    "time_complexity": "O(1) per flag evaluation",
    "space_complexity": "O(rules)",
    "applications": [
        "Canary & gradual feature rollouts",
        "Zero-downtime dark launches",
        "Deterministic A/B experiment bucketing",
    ],
    "limitations": [
        "Percentage bucketing uniformity requires sufficient user cardinality.",
        "Static rule snapshots require config reload hooks for live changes.",
    ],
    "example_input": "1,000 synthetic users evaluated against 25% rollout flag",
    "example_output": "~25% enabled, monotonic subset when raised to 50%",
}


@dataclass(frozen=True)
class FeatureRule:
    key: str
    enabled: bool = True
    rollout_pct: int = 0
    allowlist: frozenset[str] = field(default_factory=frozenset)


def user_bucket(flag_key: str, user_id: str) -> int:
    digest = hashlib.sha256(f"{flag_key}:{user_id}".encode()).digest()
    return int.from_bytes(digest[:4], "big") % 100


def is_enabled(rule: FeatureRule, user_id: str) -> bool:
    if not rule.enabled:
        return False
    if user_id in rule.allowlist:
        return True
    if rule.rollout_pct <= 0:
        return False
    if rule.rollout_pct >= 100:
        return True
    return user_bucket(rule.key, user_id) < rule.rollout_pct


def run_experiment() -> dict:
    users = [f"user-{i}" for i in range(1000)]
    rule_25 = FeatureRule(key="new_checkout", enabled=True, rollout_pct=25, allowlist=frozenset({"beta-0"}))
    rule_50 = FeatureRule(key="new_checkout", enabled=True, rollout_pct=50, allowlist=frozenset({"beta-0"}))

    enabled_25 = {u for u in users if is_enabled(rule_25, u)}
    enabled_50 = {u for u in users if is_enabled(rule_50, u)}
    monotonic = enabled_25.issubset(enabled_50)

    return build_result(
        task_id="SA-023",
        title=str(EXPERIMENT_META["title"]),
        parameters={"users": len(users), "rollouts": [25, 50]},
        metrics={
            "enabled_at_25pct": len(enabled_25),
            "enabled_at_50pct": len(enabled_50),
            "monotonic_expansion": monotonic,
            "allowlisted_beta_enabled": is_enabled(rule_25, "beta-0"),
        },
        observations=[
            f"SHA-256 bucketing enabled {len(enabled_25)}/1000 users at 25% and {len(enabled_50)}/1000 at 50%.",
            "Every user enabled at 25% remained enabled at 50% (strictly monotonic).",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
