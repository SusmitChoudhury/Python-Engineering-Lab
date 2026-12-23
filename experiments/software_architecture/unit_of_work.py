"""Unit of Work context manager providing atomic commit and rollback."""

from __future__ import annotations

from types import TracebackType

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-010",
    "title": "Unit of Work Atomic Commit/Rollback",
    "category": "software_architecture",
    "problem_statement": (
        "Group multiple account updates into an all-or-nothing business transaction "
        "that commits cleanly on success and discards partial writes on exceptions."
    ),
    "explanation": (
        "UnitOfWork clones the committed store into a staging dict on __enter__. "
        "Reads and writes touch the staging buffer; __exit__ swaps staging into the "
        "store only when commit() was explicitly called and no exception propagated."
    ),
    "time_complexity": "O(n) snapshot copy on enter/commit for n keys",
    "space_complexity": "O(n) staged working copy",
    "applications": [
        "Double-entry ledger transfers across accounts",
        "ORM session scoping per HTTP request or message handler",
        "Batch configuration updates requiring atomic visibility",
    ],
    "limitations": [
        "Full dict snapshots suit small stores; real databases use MVCC/WAL logs.",
        "Single-process simulation lacks distributed lock or isolation conflict checks.",
    ],
    "example_input": "transfer 40 from A(100) to B(20), then failing transfer of 500",
    "example_output": "committed A=60, B=60; failed transfer rolled back cleanly",
}


class AccountStore:
    def __init__(self, initial: dict[str, int]) -> None:
        self.balances = dict(initial)


class UnitOfWork:
    def __init__(self, store: AccountStore) -> None:
        self._store = store
        self._staging: dict[str, int] = {}
        self._committed = False

    def __enter__(self) -> UnitOfWork:
        self._staging = dict(self._store.balances)
        self._committed = False
        return self

    def debit(self, acct: str, amount: int) -> None:
        if self._staging[acct] < amount:
            raise ValueError(f"insufficient funds in {acct}")
        self._staging[acct] -= amount

    def credit(self, acct: str, amount: int) -> None:
        self._staging[acct] += amount

    def commit(self) -> None:
        self._committed = True

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        _exc: BaseException | None,
        _tb: TracebackType | None,
    ) -> None:
        if exc_type is None and self._committed:
            self._store.balances = self._staging


def run_experiment() -> dict:
    store = AccountStore({"A": 100, "B": 20})
    with UnitOfWork(store) as uow:
        uow.debit("A", 40)
        uow.credit("B", 40)
        uow.commit()
    after_ok = dict(store.balances)

    rolled_back = False
    try:
        with UnitOfWork(store) as uow:
            uow.credit("B", 500)
            uow.debit("A", 500)  # raises after partial credit
            uow.commit()
    except ValueError:
        rolled_back = True

    return build_result(
        task_id="SA-010",
        title=EXPERIMENT_META["title"],
        parameters={"initial_balances": {"A": 100, "B": 20}},
        metrics={
            "after_valid_transfer": after_ok,
            "after_failed_transfer": dict(store.balances),
            "rolled_back_on_error": rolled_back and store.balances == after_ok,
            "total_money_conserved": sum(store.balances.values()) == 120,
        },
        observations=[
            "Staging buffer isolated partial credit('B', 500) when the paired debit failed.",
            "Explicit commit() requirement also prevents accidental commits on early return.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
