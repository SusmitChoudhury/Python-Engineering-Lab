"""Topological DAG automation step runner using graphlib.TopologicalSorter."""

from __future__ import annotations

from collections.abc import Callable
from graphlib import CycleError, TopologicalSorter
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-021",
    "title": "Topological DAG Task Runner",
    "category": "automation",
    "problem_statement": (
        "Execute dependent automation steps strictly after all prerequisites succeed, "
        "detect dependency cycles upfront, and skip downstream tasks if an upstream step fails."
    ),
    "explanation": (
        "graphlib.TopologicalSorter computes a valid execution order using Kahn's "
        "algorithm and raises CycleError on cyclic graphs. Tracking failed steps lets "
        "the runner mark dependents as skipped instead of running on broken inputs."
    ),
    "time_complexity": "O(V + E) topological ordering for V steps and E edges",
    "space_complexity": "O(V + E) for dependency graph and result records",
    "applications": [
        "Local ETL and build pipeline orchestrators",
        "Automated deployment step sequencing with rollback guards",
        "Infrastructure provisioning dependency graphs",
    ],
    "limitations": [
        "Executes steps sequentially; parallel wave execution requires thread/async pools.",
        "Task actions share in-memory context and assume cooperative mutation.",
    ],
    "example_input": "build -> test -> package, lint -> package",
    "example_output": "execution_order=['build', 'lint', 'test', 'package'], status='ok'",
}


def run_dag(
    deps: dict[str, set[str]],
    actions: dict[str, Callable[[dict[str, Any]], Any]],
) -> dict[str, Any]:
    """Sort tasks topologically and execute each step if its prerequisites succeeded."""
    sorter: TopologicalSorter[str] = TopologicalSorter()
    for node, prereqs in sorted(deps.items()):
        sorter.add(node, *sorted(prereqs))
    order = list(sorter.static_order())

    context: dict[str, Any] = {}
    statuses: dict[str, str] = {}
    failed: set[str] = set()

    for step in order:
        if deps.get(step, set()) & failed:
            statuses[step] = "skipped"
            failed.add(step)
            continue
        try:
            context[step] = actions[step](context)
            statuses[step] = "ok"
        except Exception as exc:
            statuses[step] = f"failed:{type(exc).__name__}"
            failed.add(step)

    return {"order": order, "statuses": statuses, "outputs": context}


def run_experiment() -> dict:
    deps = {
        "fetch": set(),
        "lint": {"fetch"},
        "unit_test": {"fetch"},
        "package": {"lint", "unit_test"},
    }
    actions: dict[str, Callable[[dict[str, Any]], Any]] = {
        "fetch": lambda ctx: "src-ready",
        "lint": lambda ctx: f"linted({ctx['fetch']})",
        "unit_test": lambda ctx: "passed:42",
        "package": lambda ctx: f"dist:{ctx['lint']}+{ctx['unit_test']}",
    }
    ok_run = run_dag(deps, actions)

    cycle_detected = False
    try:
        run_dag({"a": {"b"}, "b": {"a"}}, {"a": lambda _: 1, "b": lambda _: 2})
    except CycleError:
        cycle_detected = True

    return build_result(
        task_id="AU-021",
        title=str(EXPERIMENT_META["title"]),
        parameters={"steps": sorted(deps)},
        metrics={
            "execution_order": ok_run["order"],
            "statuses": ok_run["statuses"],
            "final_artifact": ok_run["outputs"]["package"],
            "cycle_detected": cycle_detected,
        },
        observations=[
            "graphlib.TopologicalSorter ordered all four build steps after their prerequisites.",
            "Cyclic dependency graphs raised CycleError before executing any task action.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
