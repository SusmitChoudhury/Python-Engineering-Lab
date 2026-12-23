"""AST detector for unreferenced private helper functions within a Python module."""

from __future__ import annotations

import ast

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-012",
    "title": "Dead Code Finder",
    "category": "testing_quality",
    "problem_statement": (
        "Identify module-level private helper functions (leading underscore, non-dunder) "
        "that are never referenced anywhere in the module AST."
    ),
    "explanation": (
        "Stale internal helpers accumulate during refactors. Collecting top-level private "
        "function definitions and scanning all ast.Name and ast.Attribute references outside "
        "each function's own definition header flags unused helpers without false positives "
        "on public APIs or dunder hooks."
    ),
    "time_complexity": "O(N) in AST nodes",
    "space_complexity": "O(F + R) for defined helpers and referenced identifiers",
    "applications": [
        "Safe pruning of orphaned helpers after feature removal",
        "Keeping small utility modules crisp and readable",
        "Pre-review static audit supplementing linters",
    ],
    "limitations": [
        "Dynamic lookups via globals() or getattr() appear unreferenced.",
        "Recursive self-calls alone do not make an unreachable helper live.",
    ],
    "example_input": "Module with _used_helper, _unused_helper, _self_only, and public_api",
    "example_output": "Sorted list of unreferenced private helper names",
}


def find_unused_private_helpers(source: str) -> list[str]:
    """Return sorted module-level private function names with zero external references."""
    tree = ast.parse(source)
    private_defs: dict[str, ast.FunctionDef | ast.AsyncFunctionDef] = {}
    for node in tree.body:
        if (
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name.startswith("_")
            and not (node.name.startswith("__") and node.name.endswith("__"))
        ):
            private_defs[node.name] = node

    if not private_defs:
        return []

    external_refs: set[str] = set()
    # Build mapping from each node to its enclosing top-level private function (if any)
    for top in tree.body:
        owner = top.name if isinstance(top, (ast.FunctionDef, ast.AsyncFunctionDef)) and top.name in private_defs else None
        for node in ast.walk(top):
            if isinstance(node, ast.Name) and node.id != owner:
                external_refs.add(node.id)
            elif isinstance(node, ast.Attribute) and node.attr != owner:
                external_refs.add(node.attr)

    return sorted(name for name in private_defs if name not in external_refs)


def run_experiment() -> dict:
    sample = (
        "def _normalize(x):\n"
        "    return x.strip().lower()\n\n"
        "def _legacy_parse(x):\n"
        "    return x.split(',')\n\n"
        "def _self_recursive(n):\n"
        "    return 0 if n <= 0 else _self_recursive(n - 1)\n\n"
        "def public_entry(text):\n"
        "    return _normalize(text)\n"
    )
    unused = find_unused_private_helpers(sample)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"private_helpers": 3, "public_functions": 1},
        metrics={
            "unused_count": len(unused),
            "unused_names": unused,
            "ignored_self_recursion": "_self_recursive" in unused,
        },
        observations=[
            f"Flagged {len(unused)} dead private helpers: {', '.join(unused)}.",
            "Self-only recursion was detected because owner scope was excluded from external refs.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
