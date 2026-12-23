"""Dimensional star schema builder generating integer surrogate keys."""

from __future__ import annotations

import pandas as pd

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-008",
    "title": "Star Schema Surrogate-Key Builder",
    "category": "data_engineering",
    "problem_statement": (
        "Normalize denormalized operational sales records into conformed dimension tables "
        "with compact integer surrogate keys and a lean fact table."
    ),
    "explanation": (
        "Extracts unique sorted attribute combinations for each dimension (customer, product, "
        "date), assigns deterministic 1-based surrogate keys, and replaces verbose natural "
        "strings in the fact table via left merges."
    ),
    "time_complexity": "O(n log n) for dimension deduplication and key joins",
    "space_complexity": "O(n + sum(|dim_i|))",
    "applications": [
        "OLAP data mart modeling",
        "Reducing storage and join overhead in analytical warehouses",
        "Conformed dimensions across multiple fact tables",
    ],
    "limitations": [
        "Sequential surrogate keys change if historical dimension values are re-sorted on rebuild.",
        "Assumes static Type 1 dimensions rather than SCD Type 2 version lookup.",
    ],
    "example_input": "8 denormalized order line items",
    "example_output": "fact_sales plus dim_customer, dim_product, and dim_date tables",
}


def build_star_schema(orders: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Return fact_sales and dimension tables with 1-based surrogate keys."""
    df = orders.copy()
    df["order_date"] = pd.to_datetime(df["order_date"]).dt.strftime("%Y-%m-%d")

    dim_customer = (
        df[["customer_code", "segment", "country"]]
        .drop_duplicates()
        .sort_values(["customer_code", "segment", "country"])
        .reset_index(drop=True)
    )
    dim_customer.insert(0, "customer_sk", range(1, len(dim_customer) + 1))

    dim_product = (
        df[["sku", "category"]]
        .drop_duplicates()
        .sort_values(["sku", "category"])
        .reset_index(drop=True)
    )
    dim_product.insert(0, "product_sk", range(1, len(dim_product) + 1))

    dim_date = df[["order_date"]].drop_duplicates().sort_values("order_date").reset_index(drop=True)
    parsed = pd.to_datetime(dim_date["order_date"])
    dim_date.insert(0, "date_sk", parsed.dt.strftime("%Y%m%d").astype(int))
    dim_date["year"] = parsed.dt.year
    dim_date["month"] = parsed.dt.month
    dim_date["day_of_week"] = parsed.dt.day_of_week

    fact = (
        df.merge(dim_customer, on=["customer_code", "segment", "country"], how="left")
        .merge(dim_product, on=["sku", "category"], how="left")
        .merge(dim_date[["date_sk", "order_date"]], on="order_date", how="left")
    )
    fact["revenue"] = fact["qty"] * fact["unit_price"]
    fact_sales = fact[["order_id", "date_sk", "customer_sk", "product_sk", "qty", "unit_price", "revenue"]]
    return {
        "fact_sales": fact_sales.reset_index(drop=True),
        "dim_customer": dim_customer,
        "dim_product": dim_product,
        "dim_date": dim_date,
    }


def make_sample_orders() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"order_id": 1, "order_date": "2025-01-01", "customer_code": "A", "segment": "smb", "country": "US", "sku": "P1", "category": "hw", "qty": 2, "unit_price": 50.0},
            {"order_id": 2, "order_date": "2025-01-01", "customer_code": "B", "segment": "ent", "country": "DE", "sku": "P2", "category": "sw", "qty": 1, "unit_price": 120.0},
            {"order_id": 3, "order_date": "2025-01-02", "customer_code": "A", "segment": "smb", "country": "US", "sku": "P2", "category": "sw", "qty": 3, "unit_price": 120.0},
            {"order_id": 4, "order_date": "2025-01-02", "customer_code": "C", "segment": "smb", "country": "IN", "sku": "P3", "category": "hw", "qty": 4, "unit_price": 25.0},
            {"order_id": 5, "order_date": "2025-01-03", "customer_code": "B", "segment": "ent", "country": "DE", "sku": "P1", "category": "hw", "qty": 1, "unit_price": 50.0},
            {"order_id": 6, "order_date": "2025-01-03", "customer_code": "A", "segment": "smb", "country": "US", "sku": "P3", "category": "hw", "qty": 2, "unit_price": 25.0},
            {"order_id": 7, "order_date": "2025-01-04", "customer_code": "D", "segment": "ent", "country": "UK", "sku": "P2", "category": "sw", "qty": 2, "unit_price": 120.0},
            {"order_id": 8, "order_date": "2025-01-04", "customer_code": "C", "segment": "smb", "country": "IN", "sku": "P1", "category": "hw", "qty": 1, "unit_price": 50.0},
        ]
    )


def run_experiment() -> dict:
    orders = make_sample_orders()
    star = build_star_schema(orders)
    return build_result(
        task_id="DE-008",
        title=str(EXPERIMENT_META["title"]),
        parameters={"input_rows": len(orders)},
        metrics={
            "fact_rows": len(star["fact_sales"]),
            "dim_customer_rows": len(star["dim_customer"]),
            "dim_product_rows": len(star["dim_product"]),
            "dim_date_rows": len(star["dim_date"]),
            "total_revenue": float(star["fact_sales"]["revenue"].sum()),
        },
        observations=[
            "Fact table preserved all 8 order lines and exact total revenue after surrogate key joins.",
            "Date keys encode YYYYMMDD integers for fast partition pruning.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
