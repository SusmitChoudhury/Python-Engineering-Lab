"""Typed in-process Observer / Publish-Subscribe event bus."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-004",
    "title": "Typed Pub-Sub Event Bus",
    "category": "software_architecture",
    "problem_statement": (
        "Decouple domain event producers from multiple independent consumers while "
        "preserving type-keyed routing and unsubscribe lifecycle support."
    ),
    "explanation": (
        "EventBus indexes subscribers by exact event class type. Publishing an event "
        "dispatches to a snapshot of handlers subscribed to that class, allowing safe "
        "unsubscribe operations even during event delivery."
    ),
    "time_complexity": "O(s) dispatch for s subscribers of the published event type",
    "space_complexity": "O(total subscribers)",
    "applications": [
        "In-process domain event notifications (emails, metrics, cache invalidation)",
        "Plugin hook systems decoupling core logic from extensions",
        "GUI and simulation state-change broadcasting",
    ],
    "limitations": [
        "Synchronous dispatch blocks publishers if any handler is slow or raises.",
        "Lacks persistence, retries, and ordering guarantees of external brokers.",
    ],
    "example_input": "publish OrderPlaced('o1', 49.5) to audit and inventory subscribers",
    "example_output": "delivered_count=2, audit_log updated",
}


@dataclass(frozen=True, slots=True)
class OrderPlaced:
    order_id: str
    total: float


@dataclass(frozen=True, slots=True)
class OrderCancelled:
    order_id: str
    reason: str


class EventBus:
    """Synchronous typed publish-subscribe event bus."""

    def __init__(self) -> None:
        self._handlers: dict[type[object], list[Callable[[object], None]]] = defaultdict(list)

    def subscribe[E](self, event_type: type[E], handler: Callable[[E], None]) -> Callable[[], None]:
        bucket = self._handlers[event_type]
        bucket.append(handler)  # type: ignore[arg-type]

        def unsubscribe() -> None:
            if handler in bucket:  # type: ignore[comparison-overlap]
                bucket.remove(handler)  # type: ignore[arg-type]

        return unsubscribe

    def publish(self, event: object) -> int:
        handlers = list(self._handlers.get(type(event), ()))
        for fn in handlers:
            fn(event)
        return len(handlers)


def run_experiment() -> dict:
    bus = EventBus()
    audit: list[str] = []
    revenue = 0.0

    def on_placed(ev: OrderPlaced) -> None:
        nonlocal revenue
        revenue += ev.total
        audit.append(f"placed:{ev.order_id}")

    unsub_audit = bus.subscribe(OrderPlaced, on_placed)
    bus.subscribe(OrderCancelled, lambda ev: audit.append(f"cancelled:{ev.order_id}"))
    d1 = bus.publish(OrderPlaced("ORD-1", 49.5))
    d2 = bus.publish(OrderCancelled("ORD-2", "timeout"))
    unsub_audit()
    d3 = bus.publish(OrderPlaced("ORD-3", 99.0))

    return build_result(
        task_id="SA-004",
        title=EXPERIMENT_META["title"],
        parameters={"events_published": 3},
        metrics={
            "deliveries": [d1, d2, d3],
            "audit_events": audit,
            "tracked_revenue": round(revenue, 2),
        },
        observations=[
            "Handlers received only events matching their subscribed type.",
            "Unsubscribing cleanly halted future OrderPlaced deliveries without mutating iteration.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
