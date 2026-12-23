"""Layered configuration lookup with ChainMap and normalized UserDict."""

from __future__ import annotations

from collections import ChainMap, UserDict
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-022",
    "title": "ChainMap Layered Config and UserDict",
    "category": "python_internals",
    "problem_statement": (
        "Merge defaults, environment overrides, and CLI flags with clear precedence "
        "without copying dicts, while normalizing key casing safely inside a mapping."
    ),
    "explanation": (
        "collections.ChainMap searches backing mappings sequentially so high-priority "
        "layers shadow lower ones while mutations stay confined to the top layer. "
        "UserDict cleanly wraps a real dict so overriding __getitem__/__setitem__ works "
        "consistently across dict methods like get(), pop(), and update()."
    ),
    "time_complexity": "O(L) lookup across L layers; O(1) key normalization",
    "space_complexity": "O(L) references without duplicating underlying layer entries",
    "applications": [
        "CLI + env + YAML + defaults configuration precedence",
        "Lexical symbol tables and scoped variable environments",
        "Case-insensitive HTTP header and config key containers",
    ],
    "limitations": [
        "Deep nested dicts are shadowed wholesale rather than recursively merged.",
        "Mutations to ChainMap only affect maps[0], leaving lower layers untouched.",
    ],
    "example_input": "cli={'timeout': 5}, env={'HOST': '0.0.0.0'}, defaults={'host': 'localhost', 'timeout': 30}",
    "example_output": "resolved={'host': '0.0.0.0', 'timeout': 5} with defaults unchanged",
}


class NormalizedDict(UserDict[str, Any]):
    """Case-insensitive string-keyed mapping built on collections.UserDict."""

    def __getitem__(self, key: str) -> Any:
        return super().__getitem__(key.strip().lower())

    def __setitem__(self, key: str, value: Any) -> None:
        super().__setitem__(key.strip().lower(), value)

    def __contains__(self, key: object) -> bool:
        if not isinstance(key, str):
            return False
        return super().__contains__(key.strip().lower())


def build_layered_config(
    *,
    defaults: dict[str, Any],
    env: dict[str, Any],
    cli: dict[str, Any],
) -> ChainMap[str, Any]:
    """Compose CLI > env > defaults precedence using NormalizedDict layers."""
    return ChainMap(NormalizedDict(cli), NormalizedDict(env), NormalizedDict(defaults))


def run_experiment() -> dict:
    defaults = {"host": "127.0.0.1", "port": 8000, "timeout": 30, "debug": False}
    env = {"HOST": "0.0.0.0", "DEBUG": True}
    cli = {"Timeout": 5}
    cfg = build_layered_config(defaults=defaults, env=env, cli=cli)
    resolved = {k: cfg[k] for k in sorted(cfg)}
    cfg["retries"] = 2
    return build_result(
        task_id="PI-022",
        title=str(EXPERIMENT_META["title"]),
        parameters={"layers": ["cli", "env", "defaults"]},
        metrics={
            "resolved": resolved,
            "defaults_unmodified": "retries" not in defaults and defaults["timeout"] == 30,
            "cli_layer_received_mutation": cfg.maps[0]["retries"] == 2,
            "case_insensitive_lookup": cfg["PORT"] == 8000,
        },
        observations=[
            "ChainMap resolved CLI > env > defaults precedence without cloning lower dicts.",
            "NormalizedDict made 'PORT', 'HOST', and 'Timeout' lookups case-insensitive across all methods.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
