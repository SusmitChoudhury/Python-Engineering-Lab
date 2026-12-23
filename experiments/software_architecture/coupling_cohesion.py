"""Robert Martin coupling and instability metrics (Ca, Ce, I = Ce / (Ca + Ce))."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-026",
    "title": "Package Coupling & Instability Metrics",
    "category": "software_architecture",
    "problem_statement": (
        "Quantify architectural stability across modules using afferent coupling (Ca), "
        "efferent coupling (Ce), and Martin's Instability index I = Ce / (Ca + Ce)."
    ),
    "explanation": (
        "Ca counts incoming dependents; Ce counts outgoing dependencies. Modules with I near 0 "
        "are maximally stable (many depend on them, they depend on few); I near 1 is unstable/leaf. "
        "Violations occur when a stable module depends on a less stable one (SDP)."
    ),
    "time_complexity": "O(V + E)",
    "space_complexity": "O(V)",
    "applications": [
        "Evaluating Stable Dependencies Principle (SDP) in Python packages",
        "Identifying fragile core hubs before refactoring",
        "Architectural drift tracking in CI",
    ],
    "limitations": [
        "Measures static module edges only, not call frequency or interface abstractness.",
        "Standalone utility modules with Ca=0 and Ce=0 default to instability 0.0.",
    ],
    "example_input": "5-module layered package dependency graph",
    "example_output": "domain instability=0.0, cli instability=1.0",
}


def compute_coupling_metrics(graph: dict[str, list[str]]) -> dict[str, dict[str, float | int]]:
    nodes = set(graph)
    for targets in graph.values():
        nodes.update(targets)

    afferent = dict.fromkeys(nodes, 0)
    efferent = {n: len(set(graph.get(n, []))) for n in nodes}
    for src, targets in graph.items():
        for dst in set(targets):
            if dst != src:
                afferent[dst] += 1

    metrics: dict[str, dict[str, float | int]] = {}
    for mod in sorted(nodes):
        ca = afferent[mod]
        ce = efferent[mod]
        instability = round(ce / (ca + ce), 3) if (ca + ce) > 0 else 0.0
        metrics[mod] = {"ca": ca, "ce": ce, "instability": instability}
    return metrics


def find_sdp_violations(graph: dict[str, list[str]], metrics: dict[str, dict[str, float | int]]) -> list[tuple[str, str]]:
    violations: list[tuple[str, str]] = []
    for src, targets in graph.items():
        i_src = float(metrics[src]["instability"])
        for dst in set(targets):
            i_dst = float(metrics[dst]["instability"])
            if i_dst > i_src:
                violations.append((src, dst))
    return violations


def run_experiment() -> dict:
    layered = {
        "cli": ["service", "config"],
        "service": ["domain", "config"],
        "domain": [],
        "config": [],
    }
    m = compute_coupling_metrics(layered)
    sdp_bad = find_sdp_violations(layered, m)

    return build_result(
        task_id="SA-026",
        title=str(EXPERIMENT_META["title"]),
        parameters={"modules": len(m)},
        metrics={
            "domain_instability": m["domain"]["instability"],
            "cli_instability": m["cli"]["instability"],
            "sdp_violations": len(sdp_bad),
        },
        observations=[
            f"Core 'domain' achieved instability {m['domain']['instability']} while outer 'cli' measured {m['cli']['instability']}.",
            "Zero Stable Dependencies Principle (SDP) violations detected in the layered graph.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
