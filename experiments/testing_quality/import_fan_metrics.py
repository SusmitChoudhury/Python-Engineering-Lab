"""AST import graph analyzer computing fan-in, fan-out, and instability metrics."""

from __future__ import annotations

import ast
from collections import defaultdict

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-013",
    "title": "Import Fan Metrics",
    "category": "testing_quality",
    "problem_statement": (
        "Parse import statements across a set of Python modules to measure internal "
        "fan-in (dependents), fan-out (dependencies), and Robert Martin instability I = Ce / (Ca + Ce)."
    ),
    "explanation": (
        "Modules with high fan-in are stable cores where breaking edits ripple widely. "
        "Modules with high fan-out are orchestrators prone to change. Computing Ce/(Ca+Ce) "
        "from AST imports quantifies architectural coupling without runtime execution."
    ),
    "time_complexity": "O(total AST nodes across modules)",
    "space_complexity": "O(V + E) for module dependency graph",
    "applications": [
        "Spotting god-modules with excessive fan-out",
        "Identifying foundational utilities requiring strict contract tests",
        "Checking package layering rules in CI",
    ],
    "limitations": [
        "Dynamic importlib calls are invisible to static AST parsing.",
        "Tracks module-level edges, not symbol-level coupling strength.",
    ],
    "example_input": "5-module synthetic package source dictionary",
    "example_output": "Per-module fan_in, fan_out, instability, and highest-risk node",
}


def extract_imports(source: str) -> set[str]:
    """Extract imported module names from a Python source string."""
    tree = ast.parse(source)
    mods: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                mods.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            mods.add(node.module)
    return mods


def compute_fan_metrics(modules: dict[str, str]) -> dict[str, dict[str, float | int]]:
    """Compute internal fan_in (Ca), fan_out (Ce), and instability for each module."""
    known = set(modules)
    fan_out: dict[str, set[str]] = {}
    fan_in: dict[str, set[str]] = defaultdict(set)
    for mod, src in modules.items():
        deps = extract_imports(src) & known - {mod}
        fan_out[mod] = deps
        for dep in deps:
            fan_in[dep].add(mod)

    report: dict[str, dict[str, float | int]] = {}
    for mod in sorted(known):
        ca = len(fan_in[mod])
        ce = len(fan_out[mod])
        instability = round(ce / (ca + ce), 4) if (ca + ce) else 0.0
        report[mod] = {"fan_in": ca, "fan_out": ce, "instability": instability}
    return report


def run_experiment() -> dict:
    modules = {
        "core": "import json\n",
        "models": "from core import dumps\n",
        "storage": "import core\nimport models\n",
        "service": "import core\nimport models\nimport storage\n",
        "cli": "import service\nimport core\n",
    }
    report = compute_fan_metrics(modules)
    hub = max(report, key=lambda m: report[m]["fan_in"])
    volatile = max(report, key=lambda m: report[m]["instability"])
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"module_count": len(modules)},
        metrics={
            "per_module": report,
            "most_depended_core": hub,
            "most_unstable_module": volatile,
        },
        observations=[
            f"Core module '{hub}' has fan_in={report[hub]['fan_in']} and instability={report[hub]['instability']}.",
            f"Orchestrator '{volatile}' has instability={report[volatile]['instability']}.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
