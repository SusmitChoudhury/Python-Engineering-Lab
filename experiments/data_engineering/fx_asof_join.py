"""Point-in-time FX currency conversion using Pandas merge_asof."""

from __future__ import annotations

import pandas as pd

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-023",
    "title": "FX Rate As-Of Timestamp Join",
    "category": "data_engineering",
    "problem_statement": (
        "Attach the latest known foreign-exchange rate published at or before each "
        "transaction timestamp without look-ahead leakage into future quotes."
    ),
    "explanation": (
        "Sorts both trades and FX quotes by UTC timestamp and applies "
        "pd.merge_asof(..., direction='backward', by='currency', tolerance=...) to match "
        "each trade to the most recent prior quote per currency while rejecting stale rates."
    ),
    "time_complexity": "O((n + m) log(n + m)) sorting then linear merge_asof scan",
    "space_complexity": "O(n + m) sorted frames and joined output",
    "applications": [
        "Multi-currency financial revenue normalization",
        "Leak-free feature engineering for time-series ML",
        "Market microstructure quote-to-trade enrichment",
    ],
    "limitations": [
        "Strict global timestamp sort is required by merge_asof on both inputs.",
        "Trades before the first published FX quote produce null rates unless backfilled.",
    ],
    "example_input": "6 multi-currency orders matched against irregular FX quotes",
    "example_output": "USD-normalized order amounts with zero future-quote leakage",
}


def asof_convert_to_usd(
    orders: pd.DataFrame,
    fx_rates: pd.DataFrame,
    tolerance: str | None = "2D",
) -> pd.DataFrame:
    """Join each order to the latest FX rate at or before order_ts per currency."""
    left = orders.copy()
    right = fx_rates.copy()
    left["order_ts"] = pd.to_datetime(left["order_ts"], utc=True)
    right["quote_ts"] = pd.to_datetime(right["quote_ts"], utc=True)
    left = left.sort_values("order_ts").reset_index(drop=True)
    right = right.sort_values("quote_ts").reset_index(drop=True)

    tol = pd.Timedelta(tolerance) if tolerance is not None else None
    joined = pd.merge_asof(
        left,
        right,
        left_on="order_ts",
        right_on="quote_ts",
        by="currency",
        direction="backward",
        tolerance=tol,
    )
    joined["amount_usd"] = (joined["amount"] * joined["usd_rate"]).round(4)
    return joined


def run_experiment() -> dict:
    orders = pd.DataFrame(
        [
            {"order_id": 1, "currency": "EUR", "amount": 100.0, "order_ts": "2025-03-01T10:00:00Z"},
            {"order_id": 2, "currency": "EUR", "amount": 200.0, "order_ts": "2025-03-02T12:00:00Z"},
            {"order_id": 3, "currency": "GBP", "amount": 50.0, "order_ts": "2025-03-01T15:00:00Z"},
            {"order_id": 4, "currency": "GBP", "amount": 80.0, "order_ts": "2025-03-03T09:00:00Z"},
            {"order_id": 5, "currency": "EUR", "amount": 150.0, "order_ts": "2025-03-03T18:00:00Z"},
            {"order_id": 6, "currency": "JPY", "amount": 10000.0, "order_ts": "2025-03-02T08:00:00Z"},
        ]
    )
    rates = pd.DataFrame(
        [
            {"currency": "EUR", "usd_rate": 1.08, "quote_ts": "2025-03-01T08:00:00Z"},
            {"currency": "EUR", "usd_rate": 1.10, "quote_ts": "2025-03-02T10:00:00Z"},
            {"currency": "GBP", "usd_rate": 1.25, "quote_ts": "2025-03-01T08:00:00Z"},
            {"currency": "GBP", "usd_rate": 1.27, "quote_ts": "2025-03-03T08:00:00Z"},
            {"currency": "JPY", "usd_rate": 0.0067, "quote_ts": "2025-03-02T06:00:00Z"},
        ]
    )
    joined = asof_convert_to_usd(orders, rates, tolerance="2D")
    no_lookahead = bool((joined["quote_ts"] <= joined["order_ts"]).all())
    return build_result(
        task_id="DE-023",
        title=str(EXPERIMENT_META["title"]),
        parameters={"orders": len(orders), "quotes": len(rates), "tolerance": "2D"},
        metrics={
            "matched_orders": int(joined["usd_rate"].notna().sum()),
            "total_amount_usd": round(float(joined["amount_usd"].sum()), 2),
            "zero_lookahead_leakage": no_lookahead,
        },
        observations=[
            "Every matched quote satisfied quote_ts <= order_ts with zero future leakage.",
            "Per-currency grouping kept EUR, GBP, and JPY rate timelines strictly isolated.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
