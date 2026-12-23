"""Randomized Treap combining BST ordering by key and max-heap ordering by random priority."""

from __future__ import annotations

import random
from collections.abc import Iterable

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DS-025",
    "title": "Randomized Treap (BST + Heap)",
    "category": "data_structures",
    "problem_statement": (
        "Maintain a dynamically balanced ordered set with simple split/merge primitives and "
        "expected O(log n) height without tracking balance factors or node colors."
    ),
    "explanation": (
        "Every node stores a comparable key and a random heap priority. Keys obey BST order "
        "while priorities obey max-heap order. Because random priorities uniquely determine the "
        "tree shape, it has the same distribution as a BST built from a random permutation."
    ),
    "time_complexity": "search/insert/delete/split/merge O(log n) expected",
    "space_complexity": "O(n)",
    "applications": [
        "Ordered sets supporting fast range split and merge",
        "Implicit treaps for sequence reversal and range edits",
        "Simple randomized alternative to red-black trees",
    ],
    "limitations": [
        "Worst-case height is O(n) with vanishingly small probability.",
        "Requires deterministic seed injection for reproducible testing.",
    ],
    "example_input": "insert range(50) ascending with seed=42; delete evens",
    "example_output": "size=25, valid_bst_and_heap=True, height<<50",
}


class _TreapNode:
    __slots__ = ("key", "left", "priority", "right")

    def __init__(self, key: int, priority: float) -> None:
        self.key = key
        self.priority = priority
        self.left: _TreapNode | None = None
        self.right: _TreapNode | None = None


def _split(root: _TreapNode | None, key: int) -> tuple[_TreapNode | None, _TreapNode | None]:
    """Split into (< key, >= key)."""
    if root is None:
        return None, None
    if key <= root.key:
        left, root.left = _split(root.left, key)
        return left, root
    root.right, right = _split(root.right, key)
    return root, right


def _merge(left: _TreapNode | None, right: _TreapNode | None) -> _TreapNode | None:
    if left is None or right is None:
        return right if left is None else left
    if left.priority > right.priority:
        left.right = _merge(left.right, right)
        return left
    right.left = _merge(left, right.left)
    return right


class Treap:
    """Split/merge randomized treap for unique integer keys."""

    def __init__(self, items: Iterable[int] = (), seed: int = 42) -> None:
        self._root: _TreapNode | None = None
        self._rng = random.Random(seed)
        self._size = 0
        for item in items:
            self.insert(item)

    def contains(self, key: int) -> bool:
        curr = self._root
        while curr is not None:
            if key == curr.key:
                return True
            curr = curr.left if key < curr.key else curr.right
        return False

    def insert(self, key: int) -> None:
        if self.contains(key):
            return
        node = _TreapNode(key, self._rng.random())
        left, right = _split(self._root, key)
        self._root = _merge(_merge(left, node), right)
        self._size += 1

    def delete(self, key: int) -> bool:
        if not self.contains(key):
            return False
        left, rest = _split(self._root, key)
        _, right = _split(rest, key + 1)
        self._root = _merge(left, right)
        self._size -= 1
        return True

    def inorder(self) -> list[int]:
        out: list[int] = []

        def _walk(node: _TreapNode | None) -> None:
            if node is not None:
                _walk(node.left)
                out.append(node.key)
                _walk(node.right)

        _walk(self._root)
        return out

    def height(self) -> int:
        def _h(node: _TreapNode | None) -> int:
            return 0 if node is None else 1 + max(_h(node.left), _h(node.right))

        return _h(self._root)

    def is_valid(self) -> bool:
        def _check(node: _TreapNode | None, lo: int | None, hi: int | None) -> bool:
            if node is None:
                return True
            if (lo is not None and node.key <= lo) or (hi is not None and node.key >= hi):
                return False
            if node.left is not None and node.left.priority > node.priority:
                return False
            if node.right is not None and node.right.priority > node.priority:
                return False
            return _check(node.left, lo, node.key) and _check(node.right, node.key, hi)

        return _check(self._root, None, None)

    def __len__(self) -> int:
        return self._size


def run_experiment() -> dict:
    tr = Treap(range(64), seed=42)
    h_before = tr.height()
    for k in range(0, 64, 2):
        tr.delete(k)
    return build_result(
        task_id="DS-025",
        title=str(EXPERIMENT_META["title"]),
        parameters={"inserted_ascending": 64, "deleted_evens": 32, "seed": 42},
        metrics={
            "height_before_delete": h_before,
            "height_after_delete": tr.height(),
            "is_valid": tr.is_valid(),
            "remaining": len(tr),
        },
        observations=[
            "Random priorities prevented sorted input from degenerating into a linked list.",
            "Split-and-merge deletion preserved both BST key order and max-heap priority order.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
