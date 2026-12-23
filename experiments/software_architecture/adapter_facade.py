"""Adapter wrapping a legacy gateway behind a unified CheckoutFacade."""

from __future__ import annotations

from typing import Protocol

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-008",
    "title": "Legacy Adapter & Subsystem Facade",
    "category": "software_architecture",
    "problem_statement": (
        "Integrate an incompatible legacy XML/cents payment API alongside inventory and "
        "notification subsystems behind one clean domain-facing checkout interface."
    ),
    "explanation": (
        "LegacyPaymentAdapter translates decimal dollar requests to integer cents and "
        "parses legacy status strings into structured booleans. CheckoutFacade sequences "
        "inventory reservation, payment charging, and confirmation dispatch in one call."
    ),
    "time_complexity": "O(1) adapter translation and facade orchestration",
    "space_complexity": "O(n) ledger records stored in subsystem stubs",
    "applications": [
        "Anti-corruption layers shielding domain logic from third-party SDK churn",
        "Incremental strangler-fig migrations off legacy SOAP/mainframe APIs",
        "Simplified onboarding facades over multi-step billing/shipping workflows",
    ],
    "limitations": [
        "Overly broad facades can become god objects if unrelated workflows accumulate.",
        "Adapter translation loses legacy-specific metadata unless explicitly surfaced.",
    ],
    "example_input": "checkout('SKU-1', qty=2, unit_price=19.95, customer='c-7')",
    "example_output": "status='confirmed', charged_cents=3990, stock decremented",
}


class PaymentPort(Protocol):
    def charge_usd(self, customer_id: str, amount_usd: float) -> tuple[bool, str]: ...


class LegacyCentsGateway:
    """Simulated legacy API accepting integer cents and returning delimited strings."""

    def __init__(self) -> None:
        self.charges: list[tuple[str, int]] = []

    def submit_txn(self, acct: str, cents: int) -> str:
        if cents <= 0:
            return "ERR|INVALID_AMOUNT"
        self.charges.append((acct, cents))
        return f"OK|TXN-{len(self.charges)}"


class LegacyPaymentAdapter:
    def __init__(self, gateway: LegacyCentsGateway) -> None:
        self._gw = gateway

    def charge_usd(self, customer_id: str, amount_usd: float) -> tuple[bool, str]:
        cents = round(amount_usd * 100)
        code, ref = self._gw.submit_txn(customer_id, cents).split("|", 1)
        return code == "OK", ref


class CheckoutFacade:
    def __init__(self, stock: dict[str, int], payment: PaymentPort) -> None:
        self._stock = stock
        self._payment = payment
        self.notifications: list[str] = []

    def checkout(self, sku: str, qty: int, unit_price: float, customer_id: str) -> dict[str, object]:
        if self._stock.get(sku, 0) < qty:
            return {"status": "out_of_stock", "ref": None}
        ok, ref = self._payment.charge_usd(customer_id, qty * unit_price)
        if not ok:
            return {"status": "payment_failed", "ref": ref}
        self._stock[sku] -= qty
        self.notifications.append(f"{customer_id}:{sku}x{qty}:{ref}")
        return {"status": "confirmed", "ref": ref}


def run_experiment() -> dict:
    stock = {"SKU-1": 5}
    gw = LegacyCentsGateway()
    facade = CheckoutFacade(stock, LegacyPaymentAdapter(gw))
    res_ok = facade.checkout("SKU-1", qty=2, unit_price=19.95, customer_id="c-7")
    res_oos = facade.checkout("SKU-1", qty=10, unit_price=19.95, customer_id="c-7")

    return build_result(
        task_id="SA-008",
        title=EXPERIMENT_META["title"],
        parameters={"sku": "SKU-1", "initial_stock": 5, "qty": 2, "unit_price": 19.95},
        metrics={
            "first_checkout": res_ok,
            "second_checkout": res_oos,
            "remaining_stock": stock["SKU-1"],
            "legacy_charged_cents": gw.charges[0][1],
            "notifications_sent": len(facade.notifications),
        },
        observations=[
            "LegacyPaymentAdapter isolated cent-rounding and pipe-delimited parsing from callers.",
            "CheckoutFacade kept inventory decrement contingent on payment confirmation.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
