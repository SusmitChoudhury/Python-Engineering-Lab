"""Doubly linked list with sentinel nodes and O(1) splice operations."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from typing import Generic, TypeVar

from experiments._base import build_result, emit_json

T = TypeVar("T")

EXPERIMENT_META = {
    "id": "DS-003",
    "title": "Sentinel Doubly Linked List",
    "category": "data_structures",
    "problem_statement": (
        "Eliminate edge-case null branching during head/tail insertions and deletions "
        "by anchoring a doubly linked list with permanent sentinel nodes."
    ),
    "explanation": (
        "Head and tail dummy sentinels guarantee every real node has both a non-null "
        "predecessor and successor. Append, prepend, pop_front, pop_back, and node "
        "removal execute in O(1) time without special cases, supporting LRU caches."
    ),
    "time_complexity": "append/prepend/pop_front/pop_back/unlink O(1); find O(n)",
    "space_complexity": "O(n) with pointer overhead per node",
    "applications": [
        "LRU / LFU eviction lists",
        "Browser history navigation cursors",
        "Intrusive scheduler ready queues",
    ],
    "limitations": [
        "Higher per-element memory overhead and poorer CPU cache locality than lists.",
        "Random index access requires O(n) traversal.",
    ],
    "example_input": "append [10, 20, 30], prepend 5, reverse()",
    "example_output": "[30, 20, 10, 5]",
}


@dataclass(slots=True)
class ListNode(Generic[T]):
    value: T | None
    prev: ListNode[T] | None = None
    next: ListNode[T] | None = None


class DoublyLinkedList(Generic[T]):
    """Sentinel-anchored doubly linked list."""

    def __init__(self, items: Iterable[T] = ()) -> None:
        self._head: ListNode[T] = ListNode(value=None)
        self._tail: ListNode[T] = ListNode(value=None)
        self._head.next = self._tail
        self._tail.prev = self._head
        self._size = 0
        for item in items:
            self.append(item)

    def _insert_between(self, value: T, left: ListNode[T], right: ListNode[T]) -> ListNode[T]:
        node = ListNode(value=value, prev=left, next=right)
        left.next = node
        right.prev = node
        self._size += 1
        return node

    def append(self, value: T) -> ListNode[T]:
        assert self._tail.prev is not None
        return self._insert_between(value, self._tail.prev, self._tail)

    def prepend(self, value: T) -> ListNode[T]:
        assert self._head.next is not None
        return self._insert_between(value, self._head, self._head.next)

    def unlink(self, node: ListNode[T]) -> T:
        if node is self._head or node is self._tail:
            raise ValueError("Cannot unlink sentinel node")
        if node.prev is None or node.next is None:
            raise ValueError("Node is not attached to list")
        node.prev.next = node.next
        node.next.prev = node.prev
        node.prev = None
        node.next = None
        self._size -= 1
        return node.value  # type: ignore[return-value]

    def pop_front(self) -> T:
        if self._size == 0 or self._head.next is None:
            raise IndexError("pop_front from empty list")
        return self.unlink(self._head.next)

    def pop_back(self) -> T:
        if self._size == 0 or self._tail.prev is None:
            raise IndexError("pop_back from empty list")
        return self.unlink(self._tail.prev)

    def find(self, value: T) -> ListNode[T] | None:
        curr = self._head.next
        while curr is not None and curr is not self._tail:
            if curr.value == value:
                return curr
            curr = curr.next
        return None

    def reverse(self) -> None:
        curr: ListNode[T] | None = self._head
        while curr is not None:
            curr.prev, curr.next = curr.next, curr.prev
            curr = curr.prev
        self._head, self._tail = self._tail, self._head

    def __len__(self) -> int:
        return self._size

    def __iter__(self) -> Iterator[T]:
        curr = self._head.next
        while curr is not None and curr is not self._tail:
            yield curr.value  # type: ignore[misc]
            curr = curr.next


def run_experiment() -> dict:
    dll = DoublyLinkedList([10, 20, 30, 40])
    dll.prepend(5)
    target = dll.find(20)
    assert target is not None
    removed = dll.unlink(target)
    dll.reverse()
    result_list = list(dll)
    return build_result(
        task_id="DS-003",
        title=EXPERIMENT_META["title"],
        parameters={"initial_items": [10, 20, 30, 40], "prepended": 5, "unlinked": removed},
        metrics={
            "final_length": len(dll),
            "reversed_order": result_list,
            "front_after_reverse": result_list[0],
            "back_after_reverse": result_list[-1],
        },
        observations=[
            "Sentinel nodes kept unlink/insert branches identical for head, middle, and tail nodes.",
            "In-place pointer reversal completed in a single O(n) pass with O(1) extra space.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
