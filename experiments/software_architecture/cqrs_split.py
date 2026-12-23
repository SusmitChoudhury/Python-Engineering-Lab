"""CQRS separating write command handlers from optimized read projections."""

from __future__ import annotations

from dataclasses import dataclass

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-016",
    "title": "CQRS Command/Query Split",
    "category": "software_architecture",
    "problem_statement": (
        "Separate state-mutating balance commands from denormalized read summaries "
        "so writes validate domain invariants while reads execute in O(1)."
    ),
    "explanation": (
        "CommandHandler mutates the authoritative account dictionary and emits domain "
        "facts to AccountProjection. Queries read pre-aggregated totals and counts from "
        "the projection without scanning the full write ledger."
    ),
    "time_complexity": "O(1) per command write and O(1) per read summary query",
    "space_complexity": "O(a) write accounts plus O(a) read projection view",
    "applications": [
        "High-read dashboards backed by normalized transactional write stores",
        "Event-driven microservices maintaining specialized query indexes",
        "Audited financial ledgers with fast customer balance views",
    ],
    "limitations": [
        "In distributed systems, read projections introduce eventual consistency lag.",
        "Doubles model definitions when simple CRUD shares identical read/write shapes.",
    ],
    "example_input": "deposit 100, deposit 50, withdraw 30 on account 'acct-1'",
    "example_output": "balance=120, tx_count=3, total_deposited=150",
}


@dataclass(frozen=True, slots=True)
class Deposit:
    account_id: str
    amount: int


@dataclass(frozen=True, slots=True)
class Withdraw:
    account_id: str
    amount: int


class AccountReadModel:
    def __init__(self) -> None:
        self._views: dict[str, dict[str, int]] = {}

    def apply_deposit(self, account_id: str, amount: int) -> None:
        view = self._views.setdefault(account_id, {"balance": 0, "tx_count": 0, "deposited": 0})
        view["balance"] += amount
        view["tx_count"] += 1
        view["deposited"] += amount

    def apply_withdrawal(self, account_id: str, amount: int) -> None:
        view = self._views.setdefault(account_id, {"balance": 0, "tx_count": 0, "deposited": 0})
        view["balance"] -= amount
        view["tx_count"] += 1

    def get_summary(self, account_id: str) -> dict[str, int]:
        return dict(self._views.get(account_id, {"balance": 0, "tx_count": 0, "deposited": 0}))


class AccountCommandHandler:
    def __init__(self, read_model: AccountReadModel) -> None:
        self._balances: dict[str, int] = {}
        self._read_model = read_model

    def handle(self, cmd: Deposit | Withdraw) -> None:
        if cmd.amount <= 0:
            raise ValueError("amount must be positive")
        if isinstance(cmd, Deposit):
            self._balances[cmd.account_id] = self._balances.get(cmd.account_id, 0) + cmd.amount
            self._read_model.apply_deposit(cmd.account_id, cmd.amount)
        else:
            bal = self._balances.get(cmd.account_id, 0)
            if bal < cmd.amount:
                raise ValueError("insufficient funds")
            self._balances[cmd.account_id] = bal - cmd.amount
            self._read_model.apply_withdrawal(cmd.account_id, cmd.amount)


def run_experiment() -> dict:
    reads = AccountReadModel()
    writes = AccountCommandHandler(reads)
    writes.handle(Deposit("acct-1", 100))
    writes.handle(Deposit("acct-1", 50))
    writes.handle(Withdraw("acct-1", 30))
    overdraft_blocked = False
    try:
        writes.handle(Withdraw("acct-1", 500))
    except ValueError:
        overdraft_blocked = True

    summary = reads.get_summary("acct-1")
    return build_result(
        task_id="SA-016",
        title=EXPERIMENT_META["title"],
        parameters={"account_id": "acct-1", "commands": 4},
        metrics={
            "read_summary": summary,
            "overdraft_blocked": overdraft_blocked,
        },
        observations=[
            "Write handler rejected invalid overdraft without touching the read projection.",
            "Read model served balance, count, and cumulative deposits in O(1).",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
