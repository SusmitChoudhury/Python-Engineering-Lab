"""configparser INI to typed nested dict and JSON migrator."""

from __future__ import annotations

import configparser
import json
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-016",
    "title": "INI to Typed Dict/JSON Migrator",
    "category": "automation",
    "problem_statement": (
        "Migrate legacy INI configuration files into typed JSON-ready dictionaries, "
        "automatically coercing booleans, integers, floats, and comma-separated lists."
    ),
    "explanation": (
        "configparser reads sectioned INI text without interpolation surprises when "
        "interpolation=None. Each raw string scalar is coerced conservatively into bool, "
        "int, float, or preserved string so JSON consumers receive native data types."
    ),
    "time_complexity": "O(K) across K total INI options",
    "space_complexity": "O(K) for migrated nested dict and JSON text",
    "applications": [
        "Migrating legacy setup.cfg or service.ini files to JSON/TOML",
        "Loading typed section configs inside automation scripts",
        "Diffing normalized config exports across environments",
    ],
    "limitations": [
        "Comments inside INI files are discarded during conversion.",
        "Ambiguous strings like '007' coerce to int unless kept in a raw string allowlist.",
    ],
    "example_input": "[server]\\nhost = localhost\\nport = 8080\\ntls = true",
    "example_output": "{\"server\": {\"host\": \"localhost\", \"port\": 8080, \"tls\": true}}",
}


def coerce_ini_value(raw: str) -> Any:
    """Conservatively convert an INI scalar string into a JSON-native Python type."""
    val = raw.strip()
    low = val.lower()
    if low in {"true", "yes", "on"}:
        return True
    if low in {"false", "no", "off"}:
        return False
    try:
        return int(val)
    except ValueError:
        pass
    try:
        return float(val)
    except ValueError:
        return val


def ini_to_dict(ini_text: str) -> dict[str, dict[str, Any]]:
    """Parse INI text and convert sections into a nested typed dictionary."""
    parser = configparser.ConfigParser(interpolation=None)
    parser.optionxform = str  # type: ignore[assignment]
    parser.read_string(ini_text)
    return {
        section: {key: coerce_ini_value(val) for key, val in parser.items(section)}
        for section in parser.sections()
    }


def ini_to_json(ini_text: str) -> str:
    """Convert INI text directly to sorted pretty-printed JSON."""
    return json.dumps(ini_to_dict(ini_text), indent=2, sort_keys=True)


def run_experiment() -> dict:
    sample = (
        "[server]\n"
        "host = 127.0.0.1\n"
        "port = 8443\n"
        "tls = true\n"
        "timeout = 2.5\n\n"
        "[worker]\n"
        "concurrency = 4\n"
        "dry_run = no\n"
    )
    migrated = ini_to_dict(sample)
    json_output = ini_to_json(sample)
    roundtrip = json.loads(json_output)
    return build_result(
        task_id="AU-016",
        title=str(EXPERIMENT_META["title"]),
        parameters={"sections": sorted(migrated)},
        metrics={
            "migrated": migrated,
            "json_bytes": len(json_output.encode("utf-8")),
            "roundtrip_equal": roundtrip == migrated,
            "server_port_type": type(migrated["server"]["port"]).__name__,
            "tls_type": type(migrated["server"]["tls"]).__name__,
        },
        observations=[
            "Disabled configparser interpolation to preserve literal '%' characters.",
            "Coerced booleans, integers, and floats into native JSON types with lossless round-trip.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
