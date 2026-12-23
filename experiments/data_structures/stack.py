"""Stack data structure with monotonic min-tracking and expression balancing."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from typing import Generic, TypeVar

from experiments._base import build_result, emit_json

T = TypeVar("T")

EXPERIMENT_META = {
    "id": "DS-001",
    "title": "Bounded & Min-Tracking Stack",
    "category": "data_structures",
    "problem_statement": (
        "Provide LIFO storage with optional capacity enforcement, O(1) minimum element "
        "queries, and balanced delimiter verification for parsers and expression evaluators."
    ),
    "explanation": (
        "Stack backs items with a Python dynamic array while maintaining a parallel monotonic "
        "minimum stack of (value, count) pairs. Run-length encoding duplicate minimums avoids "
        "redundant entries during repeated pushes of identical values. Balanced-bracket "
        "checking pushes opening delimiters and validates matching closers in a single linear pass."
    ),
    "time_complexity": "push O(1) amortized, pop O(1), peek O(1), get_min O(1)",
    "space_complexity": "O(n) worst case; compressed auxiliary stack under duplicate minima",
    "applications": [
        "Undo/redo command stacks in editors",
        "Syntax bracket and HTML tag validation",
        "Call-frame simulation and iterative DFS traversal",
    ],
    "limitations": [
        "MinStack requires mutually comparable values supporting '<' and '=='.",
        "Not thread-safe without external locking.",
    ],
    "example_input": "push [5, 2, 2, 4, 1, 3]; check_balanced('{[()()]}')",
    "example_output": "min=1, top=3, balanced=True",
}


class Stack(Generic[T]):
    """Generic LIFO stack with optional max capacity."""

    def __init__(self, items: Iterable[T] = (), max_capacity: int | None = None) -> None:
        if max_capacity is not None and max_capacity <= 0:
            raise ValueError("max_capacity must be positive")
        self._items: list[T] = []
        self._max_capacity = max_capacity
        for item in items:
            self.push(item)

    def push(self, value: T) -> None:
        if self._max_capacity is not None and len(self._items) >= self._max_capacity:
            raise OverflowError(f"Stack capacity ({self._max_capacity}) exceeded")
        self._items.append(value)

    def pop(self) -> T:
        if not self._items:
            raise IndexError("pop from empty stack")
        return self._items.pop()

    def peek(self) -> T:
        if not self._items:
            raise IndexError("peek from empty stack")
        return self._items[-1]

    def __len__(self) -> int:
        return len(self._items)

    def __bool__(self) -> bool:
        return bool(self._items)

    def __iter__(self) -> Iterator[T]:
        return reversed(self._items)


class MinStack:
    """Stack supporting O(1) minimum lookup with run-length compressed min tracking."""

    def __init__(self) -> None:
        self._values: list[float] = []
        self._mins: list[list[float | int]] = []  # [min_val, multiplicity]

    def push(self, value: float) -> None:
        self._values.append(value)
        if not self._mins or value < self._mins[-1][0]:
            self._mins.append([value, 1])
        elif value == self._mins[-1][0]:
            self._mins[-1][1] = int(self._mins[-1][1]) + 1

    def pop(self) -> float:
        if not self._values:
            raise IndexError("pop from empty MinStack")
        val = self._values.pop()
        if val == self._mins[-1][0]:
            count = int(self._mins[-1][1]) - 1
            if count == 0:
                self._mins.pop()
            else:
                self._mins[-1][1] = count
        return val

    def get_min(self) -> float:
        if not self._mins:
            raise IndexError("get_min on empty MinStack")
        return float(self._mins[-1][0])

    @property
    def min_tracker_entries(self) -> int:
        return len(self._mins)

    def __len__(self) -> int:
        return len(self._values)


_PAIRS = {")": "(", "]": "[", "}": "{"}
_OPENERS = set(_PAIRS.values())


def is_balanced_delimiters(expression: str) -> bool:
    """Return True if all (), [], {} delimiters are properly nested and closed."""
    stack: Stack[str] = Stack()
    for ch in expression:
        if ch in _OPENERS:
            stack.push(ch)
        elif ch in _PAIRS:
            if not stack or stack.pop() != _PAIRS[ch]:
                return False
    return not stack


def run_experiment() -> dict:
    sample_values = [9, 4, 4, 4, 7, 2, 2, 8, 5, 1, 1, 6]
    ms = MinStack()
    for v in sample_values:
        ms.push(v)
    initial_min = ms.get_min()
    tracker_entries = ms.min_tracker_entries
    popped = [ms.pop() for _ in range(4)]
    after_pop_min = ms.get_min()

    expressions = ["{[()()]}", "([)]", "def f(x: list[int]) -> dict[str, int]: return {}"]
    balanced_results = {expr: is_balanced_delimiters(expr) for expr in expressions}

    return build_result(
        task_id="DS-001",
        title=EXPERIMENT_META["title"],
        parameters={"values_pushed": len(sample_values), "expressions_tested": len(expressions)},
        metrics={
            "initial_min": initial_min,
            "after_pop_min": after_pop_min,
            "min_tracker_entries": tracker_entries,
            "compression_ratio": round(len(sample_values) / tracker_entries, 2),
            "popped_tail": popped,
            "valid_expressions_matched": sum(1 for v in balanced_results.values() if v),
        },
        observations=[
            f"Run-length min tracking stored {tracker_entries} entries for {len(sample_values)} pushes.",
            "Popping both occurrences of 1 restored minimum to 2 in O(1).",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
