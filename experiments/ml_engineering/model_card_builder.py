"""Structured JSON Model Card generator with SHA-256 fingerprint and schema check."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "ML-031",
    "title": "Structured JSON Model Card Builder",
    "category": "ml_engineering",
    "problem_statement": (
        "Produce standardized, machine-validated governance model cards documenting "
        "model provenance, intended uses, metrics, subgroup slices, and known risks."
    ),
    "explanation": (
        "Builds a Mitchell-et-al.-style JSON model card dictionary, validates presence of "
        "mandatory governance sections, computes a deterministic SHA-256 artifact digest "
        "over canonical JSON, and flags missing slice parity gaps."
    ),
    "time_complexity": "O(S) over card sections and evaluation slices",
    "space_complexity": "O(S) serialized JSON card payload",
    "applications": [
        "MLOps release gating and model registry documentation",
        "Fairness and subgroup performance audit trails",
        "Reproducible experiment artifact fingerprinting",
    ],
    "limitations": [
        "Schema validation verifies structural completeness, not substantive factual accuracy.",
        "Slice parity gaps require domain-specific fairness thresholds to interpret.",
    ],
    "example_input": "Binary churn classifier metadata, metrics, and 3 regional slices",
    "example_output": "Validated JSON model card with deterministic SHA-256 digest",
}

REQUIRED_SECTIONS = (
    "model_details",
    "intended_use",
    "metrics",
    "ethical_considerations",
    "limitations",
)


def build_model_card(
    *,
    name: str,
    version: str,
    owner: str,
    task_type: str,
    intended_uses: list[str],
    out_of_scope_uses: list[str],
    metrics: dict[str, float],
    slice_metrics: dict[str, dict[str, float]],
    limitations: list[str],
    ethical_notes: list[str],
) -> dict[str, Any]:
    card: dict[str, Any] = {
        "schema_version": "1.0",
        "model_details": {
            "name": name,
            "version": version,
            "owner": owner,
            "task_type": task_type,
        },
        "intended_use": {
            "primary_uses": intended_uses,
            "out_of_scope_uses": out_of_scope_uses,
        },
        "metrics": {
            "overall": metrics,
            "slices": slice_metrics,
        },
        "ethical_considerations": ethical_notes,
        "limitations": limitations,
    }
    canonical = json.dumps(card, sort_keys=True, separators=(",", ":")).encode("utf-8")
    card["card_sha256"] = hashlib.sha256(canonical).hexdigest()
    return card


def validate_model_card(card: dict[str, Any]) -> dict[str, Any]:
    missing = [sec for sec in REQUIRED_SECTIONS if sec not in card or not card[sec]]
    slice_map = card.get("metrics", {}).get("slices", {})
    f1_vals = [float(vals["f1"]) for vals in slice_map.values() if "f1" in vals]
    max_gap = round(max(f1_vals) - min(f1_vals), 4) if len(f1_vals) >= 2 else 0.0
    return {
        "valid": len(missing) == 0,
        "missing_sections": missing,
        "slice_count": len(slice_map),
        "max_slice_f1_gap": max_gap,
    }


def run_experiment() -> dict:
    card = build_model_card(
        name="churn-logreg-baseline",
        version="1.2.0",
        owner="ml-platform",
        task_type="binary_classification",
        intended_uses=["Prioritizing proactive customer success outreach"],
        out_of_scope_uses=["Automated punitive account termination"],
        metrics={"roc_auc": 0.884, "f1": 0.762, "brier": 0.142},
        slice_metrics={
            "region_us": {"f1": 0.771, "auc": 0.891},
            "region_eu": {"f1": 0.758, "auc": 0.879},
            "region_ap": {"f1": 0.742, "auc": 0.868},
        },
        limitations=["Trained only on English-language support tickets."],
        ethical_notes=["Requires human-in-the-loop review before retention discounts."],
    )
    audit = validate_model_card(card)
    return build_result(
        task_id="ML-031",
        title=str(EXPERIMENT_META["title"]),
        parameters={"schema_version": card["schema_version"], "model_name": "churn-logreg-baseline"},
        metrics={
            **audit,
            "card_sha256_prefix": str(card["card_sha256"])[:16],
        },
        observations=[
            "Generated and validated canonical JSON model card across all 5 mandatory governance sections.",
            f"Computed maximum regional F1 disparity of {audit['max_slice_f1_gap']:.4f}.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
