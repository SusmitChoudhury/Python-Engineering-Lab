"""JSON API schema backward-compatibility checker across v1 and v2 field specs."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-027",
    "title": "API Schema Backward-Compatibility Checker",
    "category": "software_architecture",
    "problem_statement": (
        "Detect breaking API payload changes before release: removed fields, narrowed types, "
        "or newly required request parameters."
    ),
    "explanation": (
        "Compares field maps `{field: {'type': ..., 'required': bool}}` between baseline "
        "and candidate schemas. Adding optional fields is safe; removing fields, changing "
        "field types, or making optional fields required breaks existing clients."
    ),
    "time_complexity": "O(F) over schema fields",
    "space_complexity": "O(breaking changes)",
    "applications": [
        "REST/JSON contract regression gates in PRs",
        "Preventing silent breaking payload changes",
        "Automated API versioning enforcement",
    ],
    "limitations": [
        "Covers flat field dictionaries; nested sub-objects require recursive descent.",
        "Semantic changes (e.g. unit flips) without type changes are outside static schema checks.",
    ],
    "example_input": "v1 schema vs v2 candidate with 1 removed field and 1 added optional field",
    "example_output": "compatible=False, breaking=['removed_field:legacy_id']",
}


def check_compatibility(
    old_schema: dict[str, dict[str, object]],
    new_schema: dict[str, dict[str, object]],
) -> dict[str, object]:
    breaking: list[str] = []
    non_breaking: list[str] = []

    for field, old_spec in sorted(old_schema.items()):
        if field not in new_schema:
            breaking.append(f"removed_field:{field}")
            continue
        new_spec = new_schema[field]
        if old_spec.get("type") != new_spec.get("type"):
            breaking.append(f"type_changed:{field}:{old_spec.get('type')}->{new_spec.get('type')}")
        if not old_spec.get("required") and new_spec.get("required"):
            breaking.append(f"newly_required:{field}")

    for field, new_spec in sorted(new_schema.items()):
        if field not in old_schema:
            if new_spec.get("required"):
                breaking.append(f"added_required_field:{field}")
            else:
                non_breaking.append(f"added_optional_field:{field}")

    return {
        "backward_compatible": not breaking,
        "breaking_changes": breaking,
        "non_breaking_changes": non_breaking,
    }


def run_experiment() -> dict:
    v1 = {
        "task_id": {"type": "string", "required": True},
        "status": {"type": "string", "required": True},
        "duration_ms": {"type": "number", "required": False},
    }
    v2_safe = {**v1, "trigger": {"type": "string", "required": False}}
    v2_breaking = {
        "task_id": {"type": "string", "required": True},
        "status": {"type": "integer", "required": True},  # breaking type change
        "duration_ms": {"type": "number", "required": True},  # newly required
    }

    res_safe = check_compatibility(v1, v2_safe)
    res_bad = check_compatibility(v1, v2_breaking)

    return build_result(
        task_id="SA-027",
        title=str(EXPERIMENT_META["title"]),
        parameters={"v1_fields": len(v1)},
        metrics={
            "safe_upgrade_compatible": res_safe["backward_compatible"],
            "safe_non_breaking_count": len(res_safe["non_breaking_changes"]),  # type: ignore[arg-type]
            "breaking_upgrade_compatible": res_bad["backward_compatible"],
            "breaking_issues": res_bad["breaking_changes"],
        },
        observations=[
            "Adding optional field 'trigger' passed backward-compatibility verification.",
            "Changing 'status' type and tightening 'duration_ms' to required were both flagged.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
