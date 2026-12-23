"""Async correlation-ID isolation using contextvars.ContextVar."""

from __future__ import annotations

import asyncio
from contextvars import ContextVar

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-024",
    "title": "ContextVars Async Request Isolation",
    "category": "python_internals",
    "problem_statement": (
        "Propagate per-request correlation IDs across nested async awaits without "
        "threading extra arguments everywhere or leaking values between concurrent tasks."
    ),
    "explanation": (
        "ContextVar stores state inside the active execution Context rather than global "
        "or thread-local storage. Each asyncio task receives an isolated snapshot, and "
        "token-based reset() restores the prior value cleanly even on exceptions."
    ),
    "time_complexity": "O(1) get, set, and token reset",
    "space_complexity": "O(T) per active concurrent task context",
    "applications": [
        "Structured logging correlation and trace ID propagation",
        "Per-request tenant or locale context in ASGI servers",
        "Scoped database transaction metadata in async pipelines",
    ],
    "limitations": [
        "ContextVar values do not automatically flow into worker threads without copy_context().",
        "Mutating a shared mutable object (e.g. a list) inside a ContextVar bypasses isolation.",
    ],
    "example_input": "3 interleaved tasks with correlation IDs req-1, req-2, req-3",
    "example_output": "each task sees only its own correlation ID before and after await",
}

request_id_var: ContextVar[str] = ContextVar("request_id", default="none")


async def _downstream_step(delay_s: float) -> str:
    await asyncio.sleep(delay_s)
    return request_id_var.get()


async def handle_request(req_id: str, delay_s: float) -> dict[str, str | bool]:
    """Bind req_id in task-local context, verify isolation across await, then reset."""
    token = request_id_var.set(req_id)
    try:
        before = request_id_var.get()
        after = await _downstream_step(delay_s)
        return {"expected": req_id, "before": before, "after": after, "isolated": before == after == req_id}
    finally:
        request_id_var.reset(token)


async def run_concurrent_requests(requests: list[tuple[str, float]]) -> list[dict[str, str | bool]]:
    return await asyncio.gather(*(handle_request(rid, delay) for rid, delay in requests))


def run_experiment() -> dict:
    requests = [("req-alpha", 0.015), ("req-beta", 0.005), ("req-gamma", 0.010)]
    results = asyncio.run(run_concurrent_requests(requests))
    restored = request_id_var.get()
    return build_result(
        task_id="PI-024",
        title=str(EXPERIMENT_META["title"]),
        parameters={"concurrent_tasks": len(requests)},
        metrics={
            "results": results,
            "all_isolated": all(bool(r["isolated"]) for r in results),
            "default_restored": restored == "none",
        },
        observations=[
            "Interleaved async tasks preserved distinct request IDs across await boundaries.",
            "Token-based reset restored the default 'none' context after every coroutine finished.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
