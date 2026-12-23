"""Transactional Outbox pattern simulator guaranteeing reliable event relay."""

from __future__ import annotations

from dataclasses import dataclass

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-018",
    "title": "Transactional Outbox Relay Simulator",
    "category": "software_architecture",
    "problem_statement": (
        "Avoid dual-write inconsistency between database commits and message brokers "
        "by storing outgoing events in an outbox table and relaying them idempotently."
    ),
    "explanation": (
        "save_order() writes both the order record and an unpublished OutboxRecord in one "
        "atomic step. A relay worker forwards pending records to the broker; transient "
        "failures leave records pending for retry, and idempotency keys deduplicate replays."
    ),
    "time_complexity": "O(p) relay sweep for p pending outbox records",
    "space_complexity": "O(n) stored orders and outbox records",
    "applications": [
        "Reliable microservice event publication after PostgreSQL commits",
        "Webhook delivery queues resilient to downstream outages",
        "Change-data-capture (CDC) decoupled notification pipelines",
    ],
    "limitations": [
        "Guarantees at-least-once delivery; downstream consumers must remain idempotent.",
        "Polling relays add small publication latency compared with log-based CDC.",
    ],
    "example_input": "2 orders committed; broker fails on 1st relay attempt, succeeds on 2nd",
    "example_output": "published_count=2, duplicate_count=0, pending_count=0",
}


@dataclass(slots=True)
class OutboxRecord:
    event_id: str
    payload: dict[str, object]
    published: bool = False
    attempts: int = 0


class OutboxService:
    def __init__(self) -> None:
        self.orders: dict[str, int] = {}
        self.outbox: list[OutboxRecord] = []

    def create_order(self, order_id: str, total_cents: int) -> None:
        self.orders[order_id] = total_cents
        self.outbox.append(
            OutboxRecord(
                event_id=f"evt-{order_id}",
                payload={"order_id": order_id, "total_cents": total_cents},
            )
        )


class IdempotentBroker:
    def __init__(self, fail_next: int = 0) -> None:
        self.fail_next = fail_next
        self.seen_ids: set[str] = set()
        self.delivered: list[dict[str, object]] = []

    def publish(self, event_id: str, payload: dict[str, object]) -> bool:
        if self.fail_next > 0:
            self.fail_next -= 1
            return False
        if event_id not in self.seen_ids:
            self.seen_ids.add(event_id)
            self.delivered.append(payload)
        return True


def relay_pending(svc: OutboxService, broker: IdempotentBroker) -> int:
    sent = 0
    for rec in svc.outbox:
        if rec.published:
            continue
        rec.attempts += 1
        if broker.publish(rec.event_id, rec.payload):
            rec.published = True
            sent += 1
    return sent


def run_experiment() -> dict:
    svc = OutboxService()
    svc.create_order("O-1", 2500)
    svc.create_order("O-2", 4900)
    broker = IdempotentBroker(fail_next=1)
    first_pass = relay_pending(svc, broker)
    second_pass = relay_pending(svc, broker)
    # Simulate duplicate redelivery of O-1 event_id.
    broker.publish("evt-O-1", {"order_id": "O-1", "total_cents": 2500})
    pending = sum(1 for r in svc.outbox if not r.published)

    return build_result(
        task_id="SA-018",
        title=EXPERIMENT_META["title"],
        parameters={"orders": 2, "simulated_broker_failures": 1},
        metrics={
            "first_relay_sent": first_pass,
            "second_relay_sent": second_pass,
            "pending_after_retry": pending,
            "unique_delivered": len(broker.delivered),
        },
        observations=[
            "Transient broker failure left the first outbox row pending until the retry sweep.",
            "Broker deduplicated replay via event_id so downstream delivery stayed effectively once.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
