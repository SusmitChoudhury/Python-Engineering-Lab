"""Typed .env file parser with comment stripping, quote handling, and schema validation."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-008",
    "title": "Typed .env Config Loader",
    "category": "automation",
    "problem_statement": (
        "Parse .env configuration text safely, coerce values to expected int/bool/float/str "
        "types, and fail fast when required keys are missing or malformed."
    ),
    "explanation": (
        "The parser strips blank lines, comments, and optional 'export ' prefixes, splits "
        "on the first '=', unquotes paired quotes, and validates each value against a "
        "declared type schema while collecting all errors before raising."
    ),
    "time_complexity": "O(L + K) for L text lines and K schema keys",
    "space_complexity": "O(K) for parsed and validated config mapping",
    "applications": [
        "Twelve-factor CLI and microservice startup configuration",
        "CI pipeline environment validation gates",
        "Local development .env file auditing",
    ],
    "limitations": [
        "Multiline quoted values and ${VAR} interpolation are not expanded.",
        "Values should never be logged verbatim when secrets are present.",
    ],
    "example_input": "APP_PORT=8080, DEBUG=true, RATIO=0.75, APP_NAME='lab'",
    "example_output": "{'APP_PORT': 8080, 'DEBUG': True, 'RATIO': 0.75, 'APP_NAME': 'lab'}",
}

_TRUE_WORDS = {"1", "true", "yes", "on"}
_FALSE_WORDS = {"0", "false", "no", "off"}


def parse_dotenv(text: str) -> dict[str, str]:
    """Parse key=value lines from .env text without touching process environment."""
    values: dict[str, str] = {}
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            raise ValueError(f"line {lineno}: missing '=' separator")
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if not key or not all(ch.isalnum() or ch == "_" for ch in key):
            raise ValueError(f"line {lineno}: invalid key '{key}'")
        if len(val) >= 2 and val[0] == val[-1] and val[0] in {"'", '"'}:
            val = val[1:-1]
        values[key] = val
    return values


def _coerce(value: str, target_type: type[Any]) -> Any:
    if target_type is bool:
        low = value.lower()
        if low in _TRUE_WORDS:
            return True
        if low in _FALSE_WORDS:
            return False
        raise ValueError(f"invalid bool '{value}'")
    if target_type is int:
        return int(value)
    if target_type is float:
        return float(value)
    return value


def load_typed_config(
    raw_values: Mapping[str, str],
    schema: Mapping[str, type[Any]],
    *,
    required: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Validate required keys and coerce fields according to schema."""
    missing = [key for key in required if key not in raw_values or raw_values[key] == ""]
    if missing:
        raise ValueError(f"missing required keys: {', '.join(missing)}")
    result: dict[str, Any] = {}
    errors: list[str] = []
    for key, target_type in schema.items():
        if key not in raw_values:
            continue
        try:
            result[key] = _coerce(raw_values[key], target_type)
        except ValueError as exc:
            errors.append(f"{key}: {exc}")
    if errors:
        raise ValueError("; ".join(errors))
    return result


def run_experiment() -> dict:
    sample = (
        "# Service runtime configuration\n"
        "export APP_NAME=\"python-lab\"\n"
        "APP_PORT=8080\n"
        "DEBUG=true\n"
        "SAMPLE_RATE=0.25\n"
    )
    parsed = parse_dotenv(sample)
    typed = load_typed_config(
        parsed,
        {"APP_NAME": str, "APP_PORT": int, "DEBUG": bool, "SAMPLE_RATE": float},
        required=("APP_NAME", "APP_PORT"),
    )
    missing_caught = False
    try:
        load_typed_config(parsed, {"SECRET_KEY": str}, required=("SECRET_KEY",))
    except ValueError:
        missing_caught = True
    return build_result(
        task_id="AU-008",
        title=str(EXPERIMENT_META["title"]),
        parameters={"lines": len(sample.splitlines())},
        metrics={
            "typed_config": typed,
            "type_names": {k: type(v).__name__ for k, v in typed.items()},
            "missing_required_caught": missing_caught,
        },
        observations=[
            "Stripped comments, export prefix, and double quotes before typed coercion.",
            "Validator flagged missing required keys with an explicit ValueError.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
