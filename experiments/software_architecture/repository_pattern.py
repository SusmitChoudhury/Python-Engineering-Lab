"""In-memory Repository pattern providing CRUD and predicate filtering."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-009",
    "title": "In-Memory Repository Pattern",
    "category": "software_architecture",
    "problem_statement": (
        "Abstract persistence operations behind a collection-like Repository port so "
        "domain services can be tested without SQL databases or ORM sessions."
    ),
    "explanation": (
        "Repository[T] defines add, get, delete, and find_where operations using entity "
        "IDs. InMemoryRepository backs it with a dictionary while returning copies of "
        "list queries to avoid leaking internal storage references."
    ),
    "time_complexity": "O(1) add/get/delete; O(n) predicate scan",
    "space_complexity": "O(n) stored entities",
    "applications": [
        "Fast unit tests swapping SQL/NoSQL repositories with in-memory fakes",
        "Domain-driven design aggregate persistence boundaries",
        "Caching wrappers layered transparently over backing stores",
    ],
    "limitations": [
        "In-memory scans lack database query planners, indexes, and durability.",
        "Over-generic repositories can hide ORM-specific bulk optimization needs.",
    ],
    "example_input": "save 3 TaskItem records, filter active, delete 1",
    "example_output": "active_count=2 before delete, 1 after delete",
}


class HasId(Protocol):
    @property
    def id(self) -> str: ...


class InMemoryRepository[T: HasId]:
    def __init__(self) -> None:
        self._items: dict[str, T] = {}

    def save(self, entity: T) -> None:
        self._items[entity.id] = entity

    def get(self, entity_id: str) -> T | None:
        return self._items.get(entity_id)

    def delete(self, entity_id: str) -> bool:
        return self._items.pop(entity_id, None) is not None

    def find_where(self, predicate: Callable[[T], bool]) -> list[T]:
        return [item for item in self._items.values() if predicate(item)]

    def count(self) -> int:
        return len(self._items)


@dataclass(frozen=True, slots=True)
class TaskItem:
    id: str
    title: str
    status: str


def run_experiment() -> dict:
    repo: InMemoryRepository[TaskItem] = InMemoryRepository()
    repo.save(TaskItem("t1", "Design API", "open"))
    repo.save(TaskItem("t2", "Write tests", "done"))
    repo.save(TaskItem("t3", "Audit deps", "open"))
    open_before = [t.id for t in repo.find_where(lambda t: t.status == "open")]
    deleted = repo.delete("t1")
    open_after = [t.id for t in repo.find_where(lambda t: t.status == "open")]

    return build_result(
        task_id="SA-009",
        title=EXPERIMENT_META["title"],
        parameters={"initial_records": 3},
        metrics={
            "open_before_delete": open_before,
            "deleted_t1": deleted,
            "open_after_delete": open_after,
            "final_count": repo.count(),
        },
        observations=[
            "Typed HasId bound kept repository operations reusable across aggregate types.",
            "Predicate filtering returned fresh lists without exposing the internal dictionary.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
