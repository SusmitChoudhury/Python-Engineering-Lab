"""Explicit order-lifecycle finite state machine with guard checks."""

from __future__ import annotations

from enum import StrEnum

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-012",
    "title": "Explicit Finite State Machine",
    "category": "software_architecture",
    "problem_statement": (
        "Enforce legal order-lifecycle transitions explicitly and reject invalid jumps "
        "(such as shipping an unpaid order) instead of scattering boolean flags."
    ),
    "explanation": (
        "OrderFSM maps (current_state, event) pairs directly to target states in an "
        "immutable transition table. Every transition records an audit history entry, "
        "and undefined pairs fail immediately with InvalidTransitionError."
    ),
    "time_complexity": "O(1) transition table lookup",
    "space_complexity": "O(T + H) for T table entries and H history entries",
    "applications": [
        "E-commerce order, payment, and refund workflow orchestration",
        "Protocol parsers, connection lifecycles, and CI job runners",
        "Approval pipelines enforcing strict multi-step governance",
    ],
    "limitations": [
        "Flat FSMs grow quickly when orthogonal sub-states multiply (use statecharts).",
        "In-memory state requires optimistic locking for concurrent distributed updates.",
    ],
    "example_input": "created -> pay -> ship -> deliver (and rejected ship from created)",
    "example_output": "final='delivered', invalid transition raised InvalidTransitionError",
}


class OrderState(StrEnum):
    CREATED = "created"
    PAID = "paid"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class InvalidTransitionError(ValueError):
    """Raised when an event is illegal in the current FSM state."""


TRANSITIONS: dict[tuple[OrderState, str], OrderState] = {
    (OrderState.CREATED, "pay"): OrderState.PAID,
    (OrderState.CREATED, "cancel"): OrderState.CANCELLED,
    (OrderState.PAID, "ship"): OrderState.SHIPPED,
    (OrderState.PAID, "cancel"): OrderState.CANCELLED,
    (OrderState.SHIPPED, "deliver"): OrderState.DELIVERED,
}


class OrderFSM:
    def __init__(self, initial: OrderState = OrderState.CREATED) -> None:
        self.state = initial
        self.history: list[tuple[str, str, str]] = []

    def send(self, event: str) -> OrderState:
        key = (self.state, event)
        if key not in TRANSITIONS:
            raise InvalidTransitionError(f"cannot apply {event!r} in state {self.state.value!r}")
        nxt = TRANSITIONS[key]
        self.history.append((self.state.value, event, nxt.value))
        self.state = nxt
        return nxt

    def allowed_events(self) -> list[str]:
        return sorted(ev for st, ev in TRANSITIONS if st == self.state)


def run_experiment() -> dict:
    fsm = OrderFSM()
    illegal_blocked = False
    try:
        fsm.send("ship")
    except InvalidTransitionError:
        illegal_blocked = True

    for ev in ("pay", "ship", "deliver"):
        fsm.send(ev)

    return build_result(
        task_id="SA-012",
        title=EXPERIMENT_META["title"],
        parameters={"initial_state": OrderState.CREATED.value, "events": ["pay", "ship", "deliver"]},
        metrics={
            "illegal_ship_blocked": illegal_blocked,
            "final_state": fsm.state.value,
            "transition_history": [list(t) for t in fsm.history],
            "remaining_allowed_events": fsm.allowed_events(),
        },
        observations=[
            "Single transition dictionary eliminated illegal flag combinations by construction.",
            "Attempting to ship before payment raised InvalidTransitionError without mutating state.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
