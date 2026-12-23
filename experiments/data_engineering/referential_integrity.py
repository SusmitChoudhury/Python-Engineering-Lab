"""Cross-table foreign-key referential integrity and orphan row auditor."""

from __future__ import annotations

import pandas as pd

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-031",
    "title": "Referential Integrity Orphan Audit",
    "category": "data_engineering",
    "problem_statement": (
        "Validate parent-child foreign-key relationships across normalized tables where "
        "warehouses omit enforced constraints, detecting orphan keys and duplicate PKs."
    ),
    "explanation": (
        "Checks parent primary key uniqueness and tests child foreign keys against parent "
        "key sets via vectorized Series.isin(), reporting orphan counts, sample offending "
        "keys, and optional null FK violations."
    ),
    "time_complexity": "O(n + m) hash-set membership checks per constraint",
    "space_complexity": "O(|parent_keys|) set memory",
    "applications": [
        "Snowflake/BigQuery analytical star-schema validation",
        "Pre-BI publish integrity checks on fact-to-dim joins",
        "Detecting partial ETL loads and race-condition orphans",
    ],
    "limitations": [
        "Point-in-time snapshot validation can flag transient orphans during uncoordinated loads.",
        "Composite foreign keys must be tuple-encoded or joined separately.",
    ],
    "example_input": "customers/products parents linked to orders child fact table",
    "example_output": "Exact orphan FK counts and parent PK uniqueness status",
}


def audit_foreign_key(
    child: pd.DataFrame,
    child_fk: str,
    parent: pd.DataFrame,
    parent_pk: str,
    allow_null: bool = False,
) -> dict[str, object]:
    """Audit child[child_fk] -> parent[parent_pk] referential integrity."""
    parent_dup_count = int(parent.duplicated(subset=[parent_pk]).sum())
    parent_keys = set(parent[parent_pk].dropna().tolist())
    fk_series = child[child_fk]
    null_count = int(fk_series.isna().sum())
    non_null_fk = fk_series.dropna()
    orphan_mask = ~non_null_fk.isin(parent_keys)
    orphan_keys = sorted({str(v) for v in non_null_fk[orphan_mask].tolist()})
    orphan_row_count = int(orphan_mask.sum())
    null_violation = null_count if not allow_null else 0
    return {
        "constraint": f"{child_fk} -> {parent_pk}",
        "passed": parent_dup_count == 0 and orphan_row_count == 0 and null_violation == 0,
        "parent_duplicate_pks": parent_dup_count,
        "null_fk_rows": null_count,
        "orphan_row_count": orphan_row_count,
        "orphan_keys": orphan_keys,
    }


def run_experiment() -> dict:
    customers = pd.DataFrame({"customer_id": ["C1", "C2", "C3"]})
    products = pd.DataFrame({"product_id": ["P1", "P2"]})
    orders = pd.DataFrame(
        {
            "order_id": [1, 2, 3, 4, 5],
            "customer_id": ["C1", "C2", "C99", "C3", None],
            "product_id": ["P1", "P2", "P1", "P2", "P1"],
        }
    )
    cust_audit = audit_foreign_key(orders, "customer_id", customers, "customer_id", allow_null=False)
    prod_audit = audit_foreign_key(orders, "product_id", products, "product_id", allow_null=False)
    return build_result(
        task_id="DE-031",
        title=str(EXPERIMENT_META["title"]),
        parameters={"orders": len(orders), "customers": len(customers), "products": len(products)},
        metrics={
            "constraints_checked": 2,
            "constraints_passed": int(bool(cust_audit["passed"])) + int(bool(prod_audit["passed"])),
            "customer_audit": cust_audit,
            "product_audit": prod_audit,
        },
        observations=[
            "Caught orphan customer_id 'C99' and 1 unexpected null FK in the orders table.",
            "Verified orders.product_id -> products.product_id passed with zero orphans or duplicate PKs.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
