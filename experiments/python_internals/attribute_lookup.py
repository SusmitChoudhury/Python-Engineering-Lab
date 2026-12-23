"""Attribute lookup chain contrasting __getattribute__ and __getattr__."""

from __future__ import annotations

from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-011",
    "title": "Attribute Lookup Fallback Chain",
    "category": "python_internals",
    "problem_statement": (
        "Trace every attribute access on a dynamic proxy object while providing lazy "
        "fallback resolution only for missing attributes without infinite recursion."
    ),
    "explanation": (
        "__getattribute__ runs unconditionally for every lookup and must delegate via "
        "object.__getattribute__ to avoid recursion. __getattr__ runs strictly as a "
        "fallback when normal descriptor, instance __dict__, and class lookup fail."
    ),
    "time_complexity": "O(1) per attribute access plus small trace-append cost",
    "space_complexity": "O(A) for A recorded lookup trace entries",
    "applications": [
        "Lazy RPC and API client attribute proxies",
        "Access auditing and deprecation telemetry wrappers",
        "Read-only dot-notation views over nested dicts",
    ],
    "limitations": [
        "Intercepting every read in __getattribute__ adds measurable interpreter overhead.",
        "Special dunder methods bypass instance __getattribute__ during operator dispatch.",
    ],
    "example_input": "proxy = TracingProxy({'host': 'localhost'}, defaults={'port': 5432})",
    "example_output": "host hits instance __dict__; port invokes __getattr__; missing raises",
}


class TracingProxy:
    """Proxy logging __getattribute__ calls and falling back via __getattr__."""

    def __init__(self, data: dict[str, Any], defaults: dict[str, Any] | None = None) -> None:
        object.__setattr__(self, "_data", dict(data))
        object.__setattr__(self, "_defaults", dict(defaults or {}))
        object.__setattr__(self, "_trace", [])

    def __getattribute__(self, name: str) -> Any:
        if name.startswith("_"):
            return object.__getattribute__(self, name)
        trace: list[tuple[str, str]] = object.__getattribute__(self, "_trace")
        trace.append(("getattribute", name))
        try:
            return object.__getattribute__(self, name)
        except AttributeError:
            data: dict[str, Any] = object.__getattribute__(self, "_data")
            if name in data:
                trace.append(("instance_data", name))
                return data[name]
            raise

    def __getattr__(self, name: str) -> Any:
        trace: list[tuple[str, str]] = object.__getattribute__(self, "_trace")
        trace.append(("getattr_fallback", name))
        defaults: dict[str, Any] = object.__getattribute__(self, "_defaults")
        if name in defaults:
            return defaults[name]
        raise AttributeError(f"'{type(self).__name__}' object has no attribute '{name}'")

    @property
    def trace(self) -> list[tuple[str, str]]:
        return list(object.__getattribute__(self, "_trace"))


def run_experiment() -> dict:
    proxy = TracingProxy({"host": "localhost"}, defaults={"port": 5432, "tls": True})
    host = proxy.host
    port = proxy.port
    missing_raised = False
    try:
        _ = proxy.unknown_field
    except AttributeError:
        missing_raised = True
    trace = proxy.trace
    fallback_names = [name for stage, name in trace if stage == "getattr_fallback"]
    return build_result(
        task_id="PI-011",
        title=str(EXPERIMENT_META["title"]),
        parameters={"data_keys": ["host"], "default_keys": ["port", "tls"]},
        metrics={
            "host": host,
            "port": port,
            "missing_raised": missing_raised,
            "total_trace_events": len(trace),
            "fallback_names": fallback_names,
        },
        observations=[
            "__getattribute__ intercepted all public lookups including 'host', 'port', and 'unknown_field'.",
            "__getattr__ executed only for attributes absent from both class and primary data.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
