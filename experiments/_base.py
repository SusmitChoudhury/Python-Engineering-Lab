"""Shared result formatting helpers for experiment modules."""

from __future__ import annotations

import json
from typing import Any


def build_result(
    *,
    task_id: str,
    title: str,
    parameters: dict[str, Any],
    metrics: dict[str, Any],
    observations: list[str],
    limitations: list[str],
    status: str = "ok",
) -> dict[str, Any]:
    """Build a standard structured JSON result payload consumed by the lab executor."""
    return {
        "status": status,
        "task_id": task_id,
        "title": title,
        "parameters": parameters,
        "metrics": metrics,
        "observations": observations,
        "limitations": limitations,
    }


def emit_json(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, indent=2, default=str))
