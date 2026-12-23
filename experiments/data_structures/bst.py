"""Binary Search Tree with deletion, range queries, validation, and height metrics."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DS-004",
    "title": "Binary Search Tree (BST)",
    "category": "data_structures",
    "problem_statement": (
        "Maintain ordered key-value data supporting logarithmic average-case lookup, "
        "in-order sorted traversal, predecessor deletion, and inclusive range queries."
    ),
    "explanation": (
        "Each node stores a comparable key, arbitrary payload, and left/right links. "
        "Range queries prune entire subtrees outside [low, high]. Two-child deletion "
        "replaces the removed node with its in-order successor (leftmost node of right subtree)."
    ),
    "time_complexity": "search/insert/delete O(h) where h is log n balanced, n skewed",
    "space_complexity": "O(n)",
    "applications": [
        "Ordered symbol tables and indexes",
        "Range filtering over monotonic keys",
        "Educational foundation for AVL / Red-Black / B-Trees",
    ],
    "limitations": [
        "Unbalanced BST degrades to O(n) height on already-sorted insertions.",
        "Recursive helpers may hit Python's recursion limit on deeply skewed trees.",
    ],
    "example_input": "insert [50, 30, 70, 20, 40, 60, 80]; range_query(30, 65)",
    "example_output": "keys=[30, 40, 50, 60], height=3, valid=True",
}


@dataclass(slots=True)
class BSTNode:
    key: Any
    value: Any = None
    left: BSTNode | None = None
    right: BSTNode | None = None


class BinarySearchTree:
    """Iterative-insert, full-featured unbalanced Binary Search Tree."""

    def __init__(self, items: Iterable[tuple[Any, Any] | Any] = ()) -> None:
        self.root: BSTNode | None = None
        self._size = 0
        for item in items:
            if isinstance(item, tuple) and len(item) == 2:
                self.insert(item[0], item[1])
            else:
                self.insert(item, item)

    def insert(self, key: Any, value: Any = None) -> None:
        if self.root is None:
            self.root = BSTNode(key=key, value=value)
            self._size += 1
            return
        curr = self.root
        while True:
            if key == curr.key:
                curr.value = value
                return
            if key < curr.key:
                if curr.left is None:
                    curr.left = BSTNode(key=key, value=value)
                    self._size += 1
                    return
                curr = curr.left
            else:
                if curr.right is None:
                    curr.right = BSTNode(key=key, value=value)
                    self._size += 1
                    return
                curr = curr.right

    def search(self, key: Any) -> BSTNode | None:
        curr = self.root
        while curr is not None:
            if key == curr.key:
                return curr
            curr = curr.left if key < curr.key else curr.right
        return None

    def delete(self, key: Any) -> bool:
        deleted = False

        def _delete(node: BSTNode | None, target: Any) -> BSTNode | None:
            nonlocal deleted
            if node is None:
                return None
            if target < node.key:
                node.left = _delete(node.left, target)
            elif target > node.key:
                node.right = _delete(node.right, target)
            else:
                deleted = True
                if node.left is None:
                    return node.right
                if node.right is None:
                    return node.left
                succ = node.right
                while succ.left is not None:
                    succ = succ.left
                node.key, node.value = succ.key, succ.value
                node.right = _delete(node.right, succ.key)
            return node

        self.root = _delete(self.root, key)
        if deleted:
            self._size -= 1
        return deleted

    def inorder(self) -> list[Any]:
        result: list[Any] = []
        stack: list[BSTNode] = []
        curr = self.root
        while stack or curr is not None:
            while curr is not None:
                stack.append(curr)
                curr = curr.left
            curr = stack.pop()
            result.append(curr.key)
            curr = curr.right
        return result

    def range_query(self, low: Any, high: Any) -> list[Any]:
        result: list[Any] = []

        def _walk(node: BSTNode | None) -> None:
            if node is None:
                return
            if node.key > low:
                _walk(node.left)
            if low <= node.key <= high:
                result.append(node.key)
            if node.key < high:
                _walk(node.right)

        _walk(self.root)
        return result

    def height(self) -> int:
        def _h(node: BSTNode | None) -> int:
            if node is None:
                return 0
            return 1 + max(_h(node.left), _h(node.right))

        return _h(self.root)

    def is_valid(self) -> bool:
        def _check(node: BSTNode | None, lo: Any, hi: Any) -> bool:
            if node is None:
                return True
            if (lo is not None and node.key <= lo) or (hi is not None and node.key >= hi):
                return False
            return _check(node.left, lo, node.key) and _check(node.right, node.key, hi)

        return _check(self.root, None, None)

    def __len__(self) -> int:
        return self._size


def run_experiment() -> dict:
    balanced_keys = [50, 30, 70, 20, 40, 60, 80, 10, 25, 35, 45]
    skewed_keys = list(range(1, len(balanced_keys) + 1))

    bst_bal = BinarySearchTree(balanced_keys)
    bst_skew = BinarySearchTree(skewed_keys)
    range_keys = bst_bal.range_query(25, 60)
    bst_bal.delete(30)

    return build_result(
        task_id="DS-004",
        title=EXPERIMENT_META["title"],
        parameters={"node_count": len(balanced_keys), "range_query": [25, 60], "deleted_key": 30},
        metrics={
            "balanced_height": bst_bal.height(),
            "skewed_height": bst_skew.height(),
            "range_match_count": len(range_keys),
            "range_matches": range_keys,
            "valid_after_delete": bst_bal.is_valid(),
            "remaining_nodes": len(bst_bal),
        },
        observations=[
            f"Same {len(balanced_keys)} keys produced height {bst_bal.height()} in balanced order vs {bst_skew.height()} when inserted sorted.",
            "Deleting two-child node 30 preserved strict BST invariant across the entire tree.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
