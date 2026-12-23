"""Consumer-provider JSON contract verifier with nested type and range checks."""

from __future__ import annotations

from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-007",
    "title": "Contract Verifier",
    "category": "testing_quality",
    "problem_statement": (
        "Validate provider JSON payloads against consumer-declared structural contracts "
        "covering required keys, types, nested objects, arrays, and enum domains."
    ),
    "explanation": (
        "Consumer-driven contract testing catches breaking API drift early without full "
        "end-to-end staging environments. Checking required fields, exact runtime types "
        "(distinguishing bool from int), and allowed values isolates incompatibilities cleanly."
    ),
    "time_complexity": "O(N) in total JSON payload nodes",
    "space_complexity": "O(D + E) for nesting depth D and error list E",
    "applications": [
        "CI verification between microservices and frontend clients",
        "Webhook payload validation before ingestion",
        "Detecting backward-incompatible schema changes during PRs",
    ],
    "limitations": [
        "Covers a lightweight contract subset rather than full JSON Schema Draft 2020-12.",
        "Does not verify semantic business invariants across unrelated endpoints.",
    ],
    "example_input": "Order consumer contract vs valid and drifted provider responses",
    "example_output": "Violation paths listing missing keys, type mismatches, and bad enums",
}

_TYPE_MAP: dict[str, type[Any]] = {
    "str": str,
    "int": int,
    "float": float,
    "bool": bool,
    "dict": dict,
    "list": list,
}


def _type_matches(value: Any, expected: str) -> bool:
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "int":
        return isinstance(value, int) and not isinstance(value, bool)
    py_type = _TYPE_MAP.get(expected)
    return py_type is not None and isinstance(value, py_type)


def verify_contract(payload: Any, contract: dict[str, Any], *, path: str = "$") -> list[str]:
    """Return list of contract violation strings (empty means compliant)."""
    errors: list[str] = []
    expected_type = contract.get("type")
    if expected_type and not _type_matches(payload, expected_type):
        return [f"{path}: expected {expected_type}, got {type(payload).__name__}"]
    if "enum" in contract and payload not in contract["enum"]:
        errors.append(f"{path}: value {payload!r} not in allowed {contract['enum']!r}")
    if isinstance(payload, dict):
        for req in contract.get("required", []):
            if req not in payload:
                errors.append(f"{path}.{req}: missing required field")
        for key, sub_contract in contract.get("properties", {}).items():
            if key in payload:
                errors.extend(verify_contract(payload[key], sub_contract, path=f"{path}.{key}"))
    if isinstance(payload, list) and "items" in contract:
        item_contract = contract["items"]
        for idx, item in enumerate(payload):
            errors.extend(verify_contract(item, item_contract, path=f"{path}[{idx}]"))
    return errors


def run_experiment() -> dict:
    contract = {
        "type": "dict",
        "required": ["order_id", "status", "total", "items"],
        "properties": {
            "order_id": {"type": "str"},
            "status": {"type": "str", "enum": ["pending", "paid", "shipped"]},
            "total": {"type": "number"},
            "items": {
                "type": "list",
                "items": {
                    "type": "dict",
                    "required": ["sku", "qty"],
                    "properties": {"sku": {"type": "str"}, "qty": {"type": "int"}},
                },
            },
        },
    }
    good = {"order_id": "A10", "status": "paid", "total": 49.5, "items": [{"sku": "BK1", "qty": 2}]}
    bad = {"order_id": "A10", "status": "voided", "total": True, "items": [{"sku": "BK1"}]}
    good_errs = verify_contract(good, contract)
    bad_errs = verify_contract(bad, contract)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"required_fields": len(contract["required"])},
        metrics={
            "valid_payload_errors": len(good_errs),
            "broken_payload_errors": len(bad_errs),
            "caught_bool_as_number": any("total" in e for e in bad_errs),
        },
        observations=[
            "Valid provider payload passed with 0 violations.",
            f"Broken payload flagged {len(bad_errs)} violations including bool-vs-number coercion.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
