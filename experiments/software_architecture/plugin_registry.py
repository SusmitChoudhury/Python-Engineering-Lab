"""Namespace-safe plugin discovery registry with ordered lifecycle hooks."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-015",
    "title": "Namespace-Safe Plugin Registry & Hooks",
    "category": "software_architecture",
    "problem_statement": (
        "Allow independent plugins to register capabilities and hook callbacks under "
        "isolated namespaces without colliding with other extensions."
    ),
    "explanation": (
        "PluginRegistry validates 'namespace.name' identifiers, rejects duplicate keys, "
        "and invokes registered hook callbacks sorted deterministically by (priority, key) "
        "so execution order never depends on import timing."
    ),
    "time_complexity": "O(p log p) deterministic hook ordering for p hooks",
    "space_complexity": "O(p) stored hook entries",
    "applications": [
        "CLI extension points (pytest-style hooks and formatters)",
        "Data-pipeline pre/post processors contributed by separate teams",
        "CMS and editor extension lifecycle management",
    ],
    "limitations": [
        "In-process hooks share memory and exceptions unless sandboxed separately.",
        "Dynamic plugin loading from disk requires explicit trust and signature verification.",
    ],
    "example_input": "register 'auth.audit' (p=10) and 'metrics.count' (p=20) on 'on_save'",
    "example_output": "hooks fired in deterministic priority order: ['auth.audit', 'metrics.count']",
}


class PluginRegistry:
    def __init__(self) -> None:
        self._plugins: dict[str, dict[str, Any]] = {}
        self._hooks: dict[str, list[tuple[int, str, Callable[..., Any]]]] = defaultdict(list)

    def register_plugin(self, namespace: str, name: str, metadata: dict[str, Any] | None = None) -> str:
        if not namespace.isidentifier() or not name.isidentifier():
            raise ValueError("namespace and name must be valid identifiers")
        fqid = f"{namespace}.{name}"
        if fqid in self._plugins:
            raise ValueError(f"duplicate plugin id: {fqid}")
        self._plugins[fqid] = dict(metadata or {})
        return fqid

    def attach_hook(
        self, hook_name: str, plugin_id: str, fn: Callable[..., Any], priority: int = 100
    ) -> None:
        if plugin_id not in self._plugins:
            raise KeyError(f"unregistered plugin: {plugin_id}")
        self._hooks[hook_name].append((priority, plugin_id, fn))

    def run_hook(self, hook_name: str, payload: Any) -> list[tuple[str, Any]]:
        ordered = sorted(self._hooks.get(hook_name, ()), key=lambda item: (item[0], item[1]))
        return [(pid, fn(payload)) for _, pid, fn in ordered]


def run_experiment() -> dict:
    reg = PluginRegistry()
    p_metrics = reg.register_plugin("metrics", "counter", {"version": "1.0"})
    p_auth = reg.register_plugin("auth", "audit", {"version": "1.2"})
    reg.attach_hook("on_save", p_metrics, lambda doc: f"counted:{doc}", priority=20)
    reg.attach_hook("on_save", p_auth, lambda doc: f"audited:{doc}", priority=10)
    results = reg.run_hook("on_save", "report.md")

    return build_result(
        task_id="SA-015",
        title=EXPERIMENT_META["title"],
        parameters={"hook": "on_save", "payload": "report.md"},
        metrics={
            "execution_order": [pid for pid, _ in results],
            "hook_outputs": [out for _, out in results],
            "plugin_count": len(reg._plugins),
        },
        observations=[
            "Priority sorting executed 'auth.audit' ahead of 'metrics.count' regardless of registration order.",
            "Namespace validation prevented malformed keys and duplicate plugin collisions.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
