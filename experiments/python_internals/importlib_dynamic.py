"""Dynamic module spec introspection and isolated file-based loading with importlib."""

from __future__ import annotations

import importlib.util
import sys
import tempfile
from pathlib import Path
from types import ModuleType
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-019",
    "title": "Dynamic Module Spec Loading",
    "category": "python_internals",
    "problem_statement": (
        "Inspect a module source file, construct its ModuleSpec explicitly, execute it "
        "in an isolated namespace, and expose metadata without polluting global sys.modules."
    ),
    "explanation": (
        "importlib.util.spec_from_file_location builds a ModuleSpec carrying origin and "
        "loader details. module_from_spec allocates the module object, and exec_module "
        "populates it deterministically while optional cleanup removes transient entries."
    ),
    "time_complexity": "O(S) to parse and execute module source of size S",
    "space_complexity": "O(S) for compiled code object and module namespace",
    "applications": [
        "Plugin loaders for user-supplied hook scripts",
        "Dynamic benchmark and experiment discovery runners",
        "Isolated loading of generated configuration modules",
    ],
    "limitations": [
        "Executing untrusted Python files carries arbitrary code execution risk.",
        "Reloading modules with global side effects can duplicate registrations.",
    ],
    "example_input": "temp plugin_demo.py defining PLUGIN_NAME and compute(x)",
    "example_output": "spec origin inspected, compute(7) == 49, sys.modules left clean",
}


def load_module_from_path(path: Path, module_name: str, *, register: bool = False) -> tuple[ModuleType, dict[str, Any]]:
    """Create a ModuleSpec from path, execute it, and return (module, spec_info)."""
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not create module spec for {path}")
    module = importlib.util.module_from_spec(spec)
    if register:
        sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    except Exception:
        if register:
            sys.modules.pop(module_name, None)
        raise
    info = {
        "name": spec.name,
        "origin": Path(spec.origin).name if spec.origin else None,
        "has_location": spec.has_location,
        "loader": type(spec.loader).__name__,
    }
    return module, info


def run_experiment() -> dict:
    source = (
        'PLUGIN_NAME = "square_plugin"\n'
        "def compute(x: int) -> int:\n"
        "    return x * x\n"
    )
    mod_name = "_pi019_ephemeral_plugin"
    with tempfile.TemporaryDirectory() as tmp:
        plugin_path = Path(tmp) / "plugin_demo.py"
        plugin_path.write_text(source, encoding="utf-8")
        module, info = load_module_from_path(plugin_path, mod_name, register=False)
        computed = module.compute(7)
        plugin_name = module.PLUGIN_NAME
    return build_result(
        task_id="PI-019",
        title=str(EXPERIMENT_META["title"]),
        parameters={"module_name": mod_name, "register_in_sys_modules": False},
        metrics={
            "spec_info": info,
            "plugin_name": plugin_name,
            "computed_value": computed,
            "sys_modules_clean": mod_name not in sys.modules,
        },
        observations=[
            "ModuleSpec exposed origin, loader class, and location metadata prior to invocation.",
            "Ephemeral execution left sys.modules unchanged after the temporary file was removed.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
