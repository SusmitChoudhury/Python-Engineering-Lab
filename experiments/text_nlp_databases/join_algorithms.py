"""Nested-loop join vs hash join comparator on in-memory relational tables."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-023",
    "title": "Nested-Loop vs Hash Join Engine",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Compare operation counts and output equivalence between O(N*M) nested-loop "
        "equi-joins and O(N+M) hash joins on relational row lists."
    ),
    "explanation": (
        "Hash join builds an index mapping join_key -> matching right-side rows in one "
        "pass over the smaller relation, then probes each left row in O(1) average time. "
        "Comparison counters verify the asymptotic gap directly."
    ),
    "time_complexity": "Nested-loop O(N*M); Hash join O(N+M+output)",
    "space_complexity": "Nested-loop O(output); Hash join O(min(N,M)+output)",
    "applications": [
        "In-memory query execution engines",
        "ETL dataset enrichment joins",
        "Database physical operator benchmarking",
    ],
    "limitations": [
        "Hash join supports equi-joins (=) only; range predicates require nested-loop or sort-merge.",
        "Assumes build-side hash table fits comfortably in RAM.",
    ],
    "example_input": "50 orders joined with 20 customers on customer_id",
    "example_output": "identical joined rows; hash join uses ~10x fewer comparisons",
}


def nested_loop_join(
    left: list[dict[str, Any]],
    right: list[dict[str, Any]],
    *,
    left_key: str,
    right_key: str,
) -> tuple[list[dict[str, Any]], int]:
    joined: list[dict[str, Any]] = []
    comparisons = 0
    for lrow in left:
        for rrow in right:
            comparisons += 1
            if lrow.get(left_key) == rrow.get(right_key):
                joined.append({**rrow, **lrow})
    return joined, comparisons


def hash_join(
    left: list[dict[str, Any]],
    right: list[dict[str, Any]],
    *,
    left_key: str,
    right_key: str,
) -> tuple[list[dict[str, Any]], int]:
    buckets: dict[Any, list[dict[str, Any]]] = defaultdict(list)
    ops = 0
    for rrow in right:
        ops += 1
        buckets[rrow.get(right_key)].append(rrow)
    joined: list[dict[str, Any]] = []
    for lrow in left:
        ops += 1
        for rrow in buckets.get(lrow.get(left_key), ()):
            joined.append({**rrow, **lrow})
    return joined, ops


def run_experiment() -> dict:
    customers = [{"cid": i, "tier": "pro" if i % 2 == 0 else "free"} for i in range(25)]
    orders = [{"oid": k, "cid": k % 25, "amount": 10 + k} for k in range(80)]
    nl_rows, nl_ops = nested_loop_join(orders, customers, left_key="cid", right_key="cid")
    hj_rows, hj_ops = hash_join(orders, customers, left_key="cid", right_key="cid")

    return build_result(
        task_id="TN-023",
        title=str(EXPERIMENT_META["title"]),
        parameters={"left_rows": len(orders), "right_rows": len(customers)},
        metrics={
            "joined_rows": len(hj_rows),
            "outputs_identical": nl_rows == hj_rows,
            "nested_loop_comparisons": nl_ops,
            "hash_join_ops": hj_ops,
            "op_reduction_factor": round(nl_ops / hj_ops, 2),
        },
        observations=[
            f"Hash join completed in {hj_ops} probes/inserts vs {nl_ops} nested-loop comparisons ({nl_ops / hj_ops:.1f}x fewer).",
            "Both physical join operators returned identical joined rows.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
