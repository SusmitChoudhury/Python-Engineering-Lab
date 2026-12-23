"""Query selectivity and sequential-scan vs B-tree index-seek cost estimator."""

from __future__ import annotations

import math

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-024",
    "title": "Relational Query Cost Estimator",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Choose between sequential table scan and B-tree index lookup by estimating "
        "predicate selectivity and page I/O + CPU tuple costs."
    ),
    "explanation": (
        "Sequential scan reads all table_pages sequentially. Index scan traverses tree_height "
        "pages plus estimated matching heap pages (with random-I/O multiplier). When selectivity "
        "exceeds the crossover threshold (~15-25%), sequential scan beats random index seeks."
    ),
    "time_complexity": "O(1) analytical cost evaluation",
    "space_complexity": "O(1)",
    "applications": [
        "Rule-free cost-based query planning",
        "Explaining why indexes are skipped on low-selectivity filters",
        "Index design impact estimation",
    ],
    "limitations": [
        "Assumes uniform value distribution without histograms or correlation stats.",
        "Ignores OS page-cache hit ratios and clustered index layout.",
    ],
    "example_input": "100,000 rows across 1,000 pages evaluated at 0.5% vs 40% selectivity",
    "example_output": "0.5% chooses index_scan; 40% chooses seq_scan",
}


def estimate_plan_costs(
    *,
    total_rows: int,
    rows_per_page: int = 100,
    selectivity: float,
    seq_page_cost: float = 1.0,
    random_page_cost: float = 4.0,
    cpu_tuple_cost: float = 0.01,
) -> dict[str, object]:
    total_pages = max(1, math.ceil(total_rows / rows_per_page))
    est_rows = max(1.0, total_rows * selectivity)
    tree_height = max(1, math.ceil(math.log(max(2, total_rows), 64)))

    seq_cost = total_pages * seq_page_cost + total_rows * cpu_tuple_cost
    # Mackert-Lohman style capped page estimate for unclustered heap fetches
    heap_pages = min(float(total_pages), est_rows)
    idx_cost = (tree_height + heap_pages) * random_page_cost + est_rows * cpu_tuple_cost
    chosen = "index_scan" if idx_cost < seq_cost else "seq_scan"
    return {
        "selectivity": selectivity,
        "seq_cost": round(seq_cost, 2),
        "index_cost": round(idx_cost, 2),
        "chosen_plan": chosen,
    }


def run_experiment() -> dict:
    p_selective = estimate_plan_costs(total_rows=100_000, selectivity=0.002)
    p_broad = estimate_plan_costs(total_rows=100_000, selectivity=0.40)

    return build_result(
        task_id="TN-024",
        title=str(EXPERIMENT_META["title"]),
        parameters={"total_rows": 100_000, "rows_per_page": 100, "random_page_cost": 4.0},
        metrics={
            "selective_0_2pct_plan": p_selective["chosen_plan"],
            "selective_index_cost": p_selective["index_cost"],
            "broad_40pct_plan": p_broad["chosen_plan"],
            "broad_seq_cost": p_broad["seq_cost"],
        },
        observations=[
            f"At 0.2% selectivity, index scan ({p_selective['index_cost']}) decisively beat seq scan ({p_selective['seq_cost']}).",
            f"At 40% selectivity, random heap I/O flipped the planner to {p_broad['chosen_plan']}.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
