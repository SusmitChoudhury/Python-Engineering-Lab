"""Two-variable linear programming solver via feasible-corner enumeration."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-024",
    "title": "2D Linear Program Corner Solver",
    "category": "numerical_scientific",
    "problem_statement": (
        "Maximize a linear objective c1 * x + c2 * y over a bounded 2D convex polytope "
        "defined by linear inequalities a_i x + b_i y <= d_i and x, y >= 0."
    ),
    "explanation": (
        "By the Fundamental Theorem of Linear Programming, a bounded nonempty LP attains "
        "its optimum at an extreme point (vertex) of the feasible polytope. Intersecting "
        "all constraint boundary pairs (including axes) and filtering feasible vertices "
        "identifies the exact global maximum."
    ),
    "time_complexity": "O(m^3) for m half-space constraints in 2D",
    "space_complexity": "O(m^2) candidate vertices",
    "applications": [
        "Production-mix planning between two products sharing machine/labor limits",
        "Blending and diet optimization sanity checks in operations research",
        "Geometric teaching and validation baseline for general simplex solvers",
    ],
    "limitations": [
        "Corner enumeration explodes combinatorially above 2-3 variables; use simplex/interior-point.",
        "Assumes a bounded feasible region (unbounded rays are not separately flagged).",
    ],
    "example_input": "maximize 3x + 5y s.t. x<=4, 2y<=12, 3x+2y<=18, x,y>=0",
    "example_output": "x=2.0, y=6.0, objective=36.0",
}


def solve_lp_2d(
    objective: tuple[float, float],
    constraints: list[tuple[float, float, float]],
    tol: float = 1e-9,
) -> tuple[tuple[float, float], float, int]:
    """Maximize c0*x + c1*y s.t. a*x + b*y <= rhs and x >= 0, y >= 0."""
    all_lines: list[tuple[float, float, float]] = [
        *constraints,
        (-1.0, 0.0, 0.0),
        (0.0, -1.0, 0.0),
    ]
    feasible: list[tuple[float, float]] = []
    m = len(all_lines)
    for i in range(m):
        a1, b1, d1 = all_lines[i]
        for j in range(i + 1, m):
            a2, b2, d2 = all_lines[j]
            det = a1 * b2 - a2 * b1
            if abs(det) < 1e-12:
                continue
            x = (d1 * b2 - d2 * b1) / det
            y = (a1 * d2 - a2 * d1) / det
            if all(a * x + b * y <= d + tol for a, b, d in all_lines):
                feasible.append((0.0 if abs(x) < tol else x, 0.0 if abs(y) < tol else y))
    if not feasible:
        raise ValueError("linear program is infeasible")
    c0, c1 = objective
    best_pt = max(feasible, key=lambda pt: c0 * pt[0] + c1 * pt[1])
    best_val = c0 * best_pt[0] + c1 * best_pt[1]
    unique_count = len({(round(x, 8), round(y, 8)) for x, y in feasible})
    return best_pt, best_val, unique_count


def run_experiment() -> dict:
    # Classic Wyndor Glass 2D LP benchmark.
    constraints = [(1.0, 0.0, 4.0), (0.0, 2.0, 12.0), (3.0, 2.0, 18.0)]
    (x_opt, y_opt), z_opt, vertex_count = solve_lp_2d((3.0, 5.0), constraints)

    return build_result(
        task_id="NS-024",
        title=EXPERIMENT_META["title"],
        parameters={"objective": [3.0, 5.0], "constraint_count": len(constraints)},
        metrics={
            "x_opt": round(x_opt, 6),
            "y_opt": round(y_opt, 6),
            "objective_value": round(z_opt, 6),
            "feasible_vertices": vertex_count,
        },
        observations=[
            "Evaluated all pairwise boundary intersections and retained feasible polytope corners.",
            "Recovered the classic Wyndor Glass optimum at (2, 6) with objective value 36.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
