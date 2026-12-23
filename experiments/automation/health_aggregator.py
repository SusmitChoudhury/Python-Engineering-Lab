"""Multi-check readiness and liveness health status aggregator."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-024",
    "title": "Health Check Readiness Aggregator",
    "category": "automation",
    "problem_statement": (
        "Run independent critical and optional dependency probes, isolate exceptions "
        "per check, measure latency, and compute an overall healthy/degraded/unhealthy verdict."
    ),
    "explanation": (
        "Each probe runs inside a try/except block timed with perf_counter_ns(). "
        "Any failing critical check forces overall status 'unhealthy'; failing optional "
        "checks degrade status to 'degraded' without taking the service out of rotation."
    ),
    "time_complexity": "O(K) sequential check executions for K probes",
    "space_complexity": "O(K) for per-check report dictionary",
    "applications": [
        "Kubernetes /healthz and /readyz HTTP endpoints",
        "Pre-flight deployment readiness verification scripts",
        "Local workstation environment doctor commands",
    ],
    "limitations": [
        "Probes run sequentially here; slow network checks need parallel threads or timeouts.",
        "Cached snapshots may be needed to shield dependencies from aggressive polling.",
    ],
    "example_input": "db (critical: ok), cache (optional: ConnectionError), disk (critical: ok)",
    "example_output": "status='degraded', critical_failures=[], optional_failures=['cache']",
}


def run_health_checks(
    checks: dict[str, tuple[Callable[[], bool], bool]],
) -> dict[str, Any]:
    """Execute named (probe_fn, critical) checks and return aggregated health report."""
    details: dict[str, dict[str, Any]] = {}
    critical_failures: list[str] = []
    optional_failures: list[str] = []

    for name, (probe, critical) in sorted(checks.items()):
        start = time.perf_counter_ns()
        error: str | None = None
        try:
            ok = bool(probe())
        except Exception as exc:
            ok = False
            error = f"{type(exc).__name__}: {exc}"
        latency_ms = round((time.perf_counter_ns() - start) / 1_000_000.0, 4)
        details[name] = {
            "ok": ok,
            "critical": critical,
            "latency_ms": latency_ms,
            "error": error,
        }
        if not ok:
            (critical_failures if critical else optional_failures).append(name)

    if critical_failures:
        status = "unhealthy"
    elif optional_failures:
        status = "degraded"
    else:
        status = "healthy"

    return {
        "overall_status": status,
        "critical_failures": critical_failures,
        "optional_failures": optional_failures,
        "checks": details,
    }


def run_experiment() -> dict:
    def failing_cache() -> bool:
        raise ConnectionError("redis unreachable")

    report = run_health_checks(
        {
            "database": (lambda: True, True),
            "disk": (lambda: True, True),
            "cache": (failing_cache, False),
        }
    )
    return build_result(
        task_id="AU-024",
        title=str(EXPERIMENT_META["title"]),
        parameters={"check_names": sorted(report["checks"])},
        metrics=report,
        observations=[
            "Optional cache failure marked overall status 'degraded' instead of 'unhealthy'.",
            "Per-check exception isolation captured the error message and latency cleanly.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
