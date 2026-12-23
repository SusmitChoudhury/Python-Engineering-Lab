"""Hexagonal (Ports and Adapters) architecture with Protocol ports and testable core."""

from __future__ import annotations

from typing import Protocol

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-022",
    "title": "Hexagonal Ports & Adapters Core",
    "category": "software_architecture",
    "problem_statement": (
        "Decouple domain business rules from I/O infrastructure using structural "
        "Python Protocol ports so cores test deterministically with in-memory adapters."
    ),
    "explanation": (
        "BillingService depends only on PaymentPort and ReceiptStorePort Protocols rather "
        "than concrete HTTP/SQL libraries. Swapping in FakePaymentAdapter lets unit tests "
        "exercise failure and success paths without network or monkeypatching."
    ),
    "time_complexity": "O(1) domain dispatch",
    "space_complexity": "O(recorded transactions) in fake adapter",
    "applications": [
        "Clean microservice domain cores",
        "Fast deterministic CI testing without DBs",
        "Swappable cloud vendor storage adapters",
    ],
    "limitations": [
        "Protocol structural typing is checked statically by MyPy, not enforced at runtime unless @runtime_checkable.",
        "Over-abstracting trivial CRUD scripts adds unnecessary boilerplate.",
    ],
    "example_input": "Charge order ord-1 ($49.00) via FakePaymentAdapter and MemoryReceiptStore",
    "example_output": "status='paid', stored receipt count=1",
}


class PaymentPort(Protocol):
    def charge(self, order_id: str, amount_cents: int) -> bool: ...


class ReceiptStorePort(Protocol):
    def save(self, order_id: str, amount_cents: int) -> None: ...


class FakePaymentAdapter:
    def __init__(self, *, should_succeed: bool = True) -> None:
        self.should_succeed = should_succeed
        self.attempts: list[tuple[str, int]] = []

    def charge(self, order_id: str, amount_cents: int) -> bool:
        self.attempts.append((order_id, amount_cents))
        return self.should_succeed


class MemoryReceiptStore:
    def __init__(self) -> None:
        self.saved: dict[str, int] = {}

    def save(self, order_id: str, amount_cents: int) -> None:
        self.saved[order_id] = amount_cents


class OrderCheckoutService:
    def __init__(self, payment: PaymentPort, receipts: ReceiptStorePort) -> None:
        self._payment = payment
        self._receipts = receipts

    def checkout(self, order_id: str, amount_cents: int) -> str:
        if amount_cents <= 0:
            raise ValueError("amount_cents must be positive")
        if not self._payment.charge(order_id, amount_cents):
            return "declined"
        self._receipts.save(order_id, amount_cents)
        return "paid"


def run_experiment() -> dict:
    store = MemoryReceiptStore()
    ok_service = OrderCheckoutService(FakePaymentAdapter(should_succeed=True), store)
    fail_service = OrderCheckoutService(FakePaymentAdapter(should_succeed=False), store)

    s1 = ok_service.checkout("ord-101", 4900)
    s2 = fail_service.checkout("ord-102", 2500)

    return build_result(
        task_id="SA-022",
        title=str(EXPERIMENT_META["title"]),
        parameters={"orders_processed": 2},
        metrics={
            "ord_101_status": s1,
            "ord_102_status": s2,
            "receipts_persisted": len(store.saved),
        },
        observations=[
            "OrderCheckoutService operated strictly against Protocol ports with zero concrete coupling.",
            "Declined order ord-102 triggered zero receipt persistence writes.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
