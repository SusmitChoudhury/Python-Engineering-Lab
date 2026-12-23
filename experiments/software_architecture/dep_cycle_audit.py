"""Module import dependency cycle detector using Tarjan/DFS coloring."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-025",
    "title": "Module Dependency Cycle Auditor",
    "category": "software_architecture",
    "problem_statement": (
        "Detect circular import dependencies across package graphs early before they "
        "trigger partial-initialization ImportErrors at runtime."
    ),
    "explanation": (
        "Performs 3-color DFS (unvisited, visiting, done) across an adjacency map of "
        "module imports. Any edge pointing to a 'visiting' ancestor yields the exact cycle path."
    ),
    "time_complexity": "O(V + E)",
    "space_complexity": "O(V) recursion/color state",
    "applications": [
        "CI architectural boundary enforcement",
        "Layered monolith refactoring triage",
        "Preventing circular import runtime crashes",
    ],
    "limitations": [
        "Operates on explicit dependency maps; dynamic importlib calls require runtime tracing.",
        "Reports discovered back-edge cycles rather than enumerating all elementary cycles.",
    ],
    "example_input": "Clean layered graph vs graph with services -> domain -> services cycle",
    "example_output": "clean=0 cycles, cyclic=1 cycle detected",
}


def find_dependency_cycles(deps: dict[str, list[str]]) -> list[list[str]]:
    state: dict[str, int] = {}  # 0=unvisited, 1=visiting, 2=done
    stack: list[str] = []
    cycles: list[list[str]] = []

    def _dfs(node: str) -> None:
        state[node] = 1
        stack.append(node)
        for nxt in deps.get(node, []):
            nxt_state = state.get(nxt, 0)
            if nxt_state == 1:
                idx = stack.index(nxt)
                cycles.append([*stack[idx:], nxt])
            elif nxt_state == 0:
                _dfs(nxt)
        stack.pop()
        state[node] = 2

    for mod in sorted(deps):
        if state.get(mod, 0) == 0:
            _dfs(mod)
    return cycles


def run_experiment() -> dict:
    clean_arch = {
        "api": ["service", "schema"],
        "service": ["domain", "repo"],
        "repo": ["domain"],
        "schema": [],
        "domain": [],
    }
    broken_arch = {
        **clean_arch,
        "domain": ["api"],  # introduces cycle
    }
    clean_cycles = find_dependency_cycles(clean_arch)
    broken_cycles = find_dependency_cycles(broken_arch)

    return build_result(
        task_id="SA-025",
        title=str(EXPERIMENT_META["title"]),
        parameters={"modules": len(clean_arch)},
        metrics={
            "clean_cycle_count": len(clean_cycles),
            "broken_cycle_count": len(broken_cycles),
            "detected_cycle_path": broken_cycles[0] if broken_cycles else [],
        },
        observations=[
            "Layered clean architecture passed with zero circular dependencies.",
            "Adding domain -> api immediately surfaced the exact cycle path.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
