"""Double-ended queue (Deque) built on a sentinel-bounded doubly linked list."""

from __future__ import annotations

from collections.abc import Iterable, Iterator

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DS-017",
    "title": "Doubly-Linked Deque",
    "category": "data_structures",
    "problem_statement": (
        "Provide symmetric O(1) insertion, inspection, and removal at both ends of a sequence "
        "without contiguous array shifting or amortized resize pauses."
    ),
    "explanation": (
        "Permanent head and tail sentinel nodes eliminate empty/single-element branches. "
        "push_front/pop_front operate next to head, while push_back/pop_back operate next to "
        "tail. Rotation splices items between ends without reallocating backing storage."
    ),
    "time_complexity": "push/pop/peek at either end O(1); rotate(k) O(|k|)",
    "space_complexity": "O(n) node objects",
    "applications": [
        "Work-stealing task scheduler queues",
        "Sliding-window and palindrome evaluators",
        "Bounded undo/redo command histories",
    ],
    "limitations": [
        "Per-node object overhead is larger than Python's block-based collections.deque.",
        "Random indexing is O(n) rather than O(1).",
    ],
    "example_input": "push_back [1,2,3]; push_front 0; rotate(1)",
    "example_output": "[3, 0, 1, 2]",
}


class _DequeNode[T]:
    __slots__ = ("next", "prev", "value")

    def __init__(self, value: T) -> None:
        self.value = value
        self.prev: _DequeNode[T] | None = None
        self.next: _DequeNode[T] | None = None


class Deque[T]:
    """Generic doubly-linked double-ended queue with sentinel nodes."""

    def __init__(self, items: Iterable[T] = ()) -> None:
        self._head: _DequeNode[T] = _DequeNode(None)  # type: ignore[arg-type]
        self._tail: _DequeNode[T] = _DequeNode(None)  # type: ignore[arg-type]
        self._head.next = self._tail
        self._tail.prev = self._head
        self._size = 0
        for item in items:
            self.push_back(item)

    def _insert_between(self, left: _DequeNode[T], right: _DequeNode[T], value: T) -> None:
        node = _DequeNode(value)
        node.prev = left
        node.next = right
        left.next = node
        right.prev = node
        self._size += 1

    def _remove(self, node: _DequeNode[T]) -> T:
        assert node.prev is not None and node.next is not None
        node.prev.next = node.next
        node.next.prev = node.prev
        self._size -= 1
        return node.value

    def push_front(self, value: T) -> None:
        assert self._head.next is not None
        self._insert_between(self._head, self._head.next, value)

    def push_back(self, value: T) -> None:
        assert self._tail.prev is not None
        self._insert_between(self._tail.prev, self._tail, value)

    def pop_front(self) -> T:
        if self._size == 0 or self._head.next is None:
            raise IndexError("pop_front from empty deque")
        return self._remove(self._head.next)

    def pop_back(self) -> T:
        if self._size == 0 or self._tail.prev is None:
            raise IndexError("pop_back from empty deque")
        return self._remove(self._tail.prev)

    def peek_front(self) -> T:
        if self._size == 0 or self._head.next is None:
            raise IndexError("peek_front from empty deque")
        return self._head.next.value

    def peek_back(self) -> T:
        if self._size == 0 or self._tail.prev is None:
            raise IndexError("peek_back from empty deque")
        return self._tail.prev.value

    def rotate(self, steps: int = 1) -> None:
        if self._size <= 1:
            return
        k = steps % self._size
        for _ in range(k):
            self.push_front(self.pop_back())

    def __len__(self) -> int:
        return self._size

    def __iter__(self) -> Iterator[T]:
        curr = self._head.next
        while curr is not None and curr is not self._tail:
            yield curr.value
            curr = curr.next


def run_experiment() -> dict:
    dq: Deque[int] = Deque([1, 2, 3])
    dq.push_front(0)
    dq.push_back(4)
    dq.rotate(2)
    snapshot = list(dq)
    front = dq.pop_front()
    back = dq.pop_back()
    return build_result(
        task_id="DS-017",
        title=str(EXPERIMENT_META["title"]),
        parameters={"initial": [1, 2, 3], "rotate_steps": 2},
        metrics={
            "after_rotate": snapshot,
            "popped_front": front,
            "popped_back": back,
            "remaining": list(dq),
        },
        observations=[
            "Both ends supported O(1) push and pop without resizing or shifting elements.",
            "Right-rotation by 2 moved tail items [3, 4] cleanly to the front.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
