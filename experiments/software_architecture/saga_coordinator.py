"""Saga coordinator executing multi-step workflows with reverse compensation."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-019",
    "title": "Saga Compensation Coordinator",
    "category": "software_architecture",
    "problem_statement": (
        "Coordinate multi-service workflows without distributed 2-phase locks by "
        "running compensating rollback actions in reverse order when any step fails."
    ),
    "explanation": (
        "Each SagaStep pairs a forward action with its compensating undo callable. "
        "SagaCoordinator executes steps sequentially, pushing completed steps onto a "
        "stack; on failure, it pops and compensates completed steps in LIFO order."
    ),
    "time_complexity": "O(s) forward steps and up to O(s) compensations",
    "space_complexity": "O(s) completed-step stack",
    "applications": [
        "Travel booking spanning flights, hotels, and payment captures",
        "E-commerce fulfillment reserving stock, billing, and shipping labels",
        "Cloud resource provisioning tearing down partial infrastructure on failure",
    ],
    "limitations": [
        "Compensating actions must be idempotent and semantically reversible.",
        "Intermediate states are briefly visible before compensation finishes.",
    ],
    "example_input": "3-step booking saga where step 3 ('notify_carrier') fails",
    "example_output": "status='compensated', rolled back ['capture_payment', 'reserve_stock']",
}


@dataclass(frozen=True, slots=True)
class SagaStep:
    name: str
    action: Callable[[], None]
    compensate: Callable[[], None]


def run_saga(steps: list[SagaStep]) -> tuple[bool, list[str], str | None]:
    """Execute saga steps; return (succeeded, compensated_names, failed_step)."""
    completed: list[SagaStep] = []
    for step in steps:
        try:
            step.action()
            completed.append(step)
        except Exception:
            rolled_back: list[str] = []
            for done in reversed(completed):
                done.compensate()
                rolled_back.append(done.name)
            return False, rolled_back, step.name
    return True, [], None


def run_experiment() -> dict:
    log: list[str] = []

    def fail_carrier() -> None:
        log.append("carrier:failed")
        raise RuntimeError("carrier unavailable")

    steps = [
        SagaStep("reserve_stock", lambda: log.append("stock:reserved"), lambda: log.append("stock:released")),
        SagaStep("capture_payment", lambda: log.append("payment:captured"), lambda: log.append("payment:refunded")),
        SagaStep("book_carrier", fail_carrier, lambda: log.append("carrier:cancelled")),
    ]
    ok, compensated, failed = run_saga(steps)

    return build_result(
        task_id="SA-019",
        title=EXPERIMENT_META["title"],
        parameters={"steps": [s.name for s in steps]},
        metrics={
            "succeeded": ok,
            "failed_step": failed,
            "compensated_in_order": compensated,
            "execution_log": log,
        },
        observations=[
            "Completed steps compensated strictly in reverse LIFO order after step 3 failed.",
            "The failing step itself was not compensated because it never succeeded.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
