"""Layered configuration resolver tracking provenance across default/file/env/CLI."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-030",
    "title": "Layered Configuration Precedence",
    "category": "software_architecture",
    "problem_statement": (
        "Resolve settings deterministically across defaults, config files, environment "
        "variables, and CLI flags while recording which layer supplied every final value."
    ),
    "explanation": (
        "Iterates sources from lowest to highest precedence (default < file < env < cli), "
        "skipping None overrides so unset CLI flags never clobber explicit environment values. "
        "Stores provenance alongside resolved values for debugging."
    ),
    "time_complexity": "O(L * K) for L layers and K keys",
    "space_complexity": "O(K) resolved map + provenance",
    "applications": [
        "12-factor CLI and microservice configuration",
        "Debugging unexpected runtime overrides",
        "Typed application startup validation",
    ],
    "limitations": [
        "Top-level flat key merging; deep nested overrides require recursive merging.",
        "Secrets in provenance output should be masked before logging.",
    ],
    "example_input": "4 layers for timeout, retries, mode, and log_level",
    "example_output": "CLI wins over env > file > default with exact source tags",
}


@dataclass(frozen=True)
class ConfigResolution:
    values: dict[str, Any]
    sources: dict[str, str]


def resolve_config(layers: list[tuple[str, dict[str, Any]]]) -> ConfigResolution:
    values: dict[str, Any] = {}
    sources: dict[str, str] = {}
    for layer_name, mapping in layers:
        for key, val in mapping.items():
            if val is not None:
                values[key] = val
                sources[key] = layer_name
    return ConfigResolution(values=values, sources=sources)


def run_experiment() -> dict:
    resolved = resolve_config(
        [
            ("default", {"timeout": 60, "retries": 2, "mode": "safe", "log_level": "INFO"}),
            ("file", {"timeout": 90, "retries": 3}),
            ("env", {"timeout": 120, "log_level": "WARNING"}),
            ("cli", {"timeout": None, "mode": "strict"}),  # None must not override env!
        ]
    )

    return build_result(
        task_id="SA-030",
        title=str(EXPERIMENT_META["title"]),
        parameters={"layers": 4, "keys": len(resolved.values)},
        metrics={
            "timeout_resolved": resolved.values["timeout"],
            "timeout_source": resolved.sources["timeout"],
            "mode_source": resolved.sources["mode"],
            "retries_source": resolved.sources["retries"],
        },
        observations=[
            "None CLI flag preserved env timeout=120 instead of resetting it.",
            "Provenance map recorded the exact winning layer for every configuration key.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
