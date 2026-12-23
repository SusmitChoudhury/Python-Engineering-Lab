"""Self-balancing AVL binary search tree with rotations, deletion, and height checks."""

from __future__ import annotations

from collections.abc import Iterable

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DS-009",
    "title": "Self-Balancing AVL Tree",
    "category": "data_structures",
    "problem_statement": (
        "Maintain sorted keys under adversarial insertion and deletion orders while guaranteeing "
        "strict O(log n) lookup, insert, and delete latency."
    ),
    "explanation": (
        "Each node stores its subtree height and rebalances whenever the left-right balance "
        "factor falls outside [-1, 1]. Single rotations fix LL/RR skews and double rotations fix "
        "LR/RL zig-zags, keeping worst-case height bounded by roughly 1.44 * log2(n)."
    ),
    "time_complexity": "search/insert/delete O(log n) worst case; inorder O(n)",
    "space_complexity": "O(n) nodes plus O(log n) recursion stack",
    "applications": [
        "Read-heavy in-memory ordered indexes",
        "Deterministic worst-case latency scheduling maps",
        "Educational baseline for balanced search trees",
    ],
    "limitations": [
        "More rotations on write-heavy workloads than red-black trees.",
        "Recursive implementation assumes comparable, unique keys.",
    ],
    "example_input": "insert range(1, 32) ascending; delete [8, 16, 24]",
    "example_output": "height=5, balanced=True, count=28",
}


class _AVLNode:
    __slots__ = ("height", "key", "left", "right")

    def __init__(self, key: int) -> None:
        self.key = key
        self.left: _AVLNode | None = None
        self.right: _AVLNode | None = None
        self.height = 1


def _h(node: _AVLNode | None) -> int:
    return 0 if node is None else node.height


def _update(node: _AVLNode) -> None:
    node.height = 1 + max(_h(node.left), _h(node.right))


def _balance(node: _AVLNode | None) -> int:
    return 0 if node is None else _h(node.left) - _h(node.right)


def _rotate_right(y: _AVLNode) -> _AVLNode:
    x = y.left
    assert x is not None
    t2 = x.right
    x.right = y
    y.left = t2
    _update(y)
    _update(x)
    return x


def _rotate_left(x: _AVLNode) -> _AVLNode:
    y = x.right
    assert y is not None
    t2 = y.left
    y.left = x
    x.right = t2
    _update(x)
    _update(y)
    return y


def _rebalance(node: _AVLNode) -> _AVLNode:
    _update(node)
    bf = _balance(node)
    if bf > 1:
        assert node.left is not None
        if _balance(node.left) < 0:
            node.left = _rotate_left(node.left)
        return _rotate_right(node)
    if bf < -1:
        assert node.right is not None
        if _balance(node.right) > 0:
            node.right = _rotate_right(node.right)
        return _rotate_left(node)
    return node


class AVLTree:
    """Height-balanced binary search tree for unique integer keys."""

    def __init__(self, items: Iterable[int] = ()) -> None:
        self._root: _AVLNode | None = None
        self._size = 0
        for item in items:
            self.insert(item)

    def insert(self, key: int) -> None:
        inserted = False

        def _ins(node: _AVLNode | None) -> _AVLNode:
            nonlocal inserted
            if node is None:
                inserted = True
                return _AVLNode(key)
            if key < node.key:
                node.left = _ins(node.left)
            elif key > node.key:
                node.right = _ins(node.right)
            else:
                return node
            return _rebalance(node)

        self._root = _ins(self._root)
        if inserted:
            self._size += 1

    def delete(self, key: int) -> bool:
        removed = False

        def _min_node(node: _AVLNode) -> _AVLNode:
            while node.left is not None:
                node = node.left
            return node

        def _del(node: _AVLNode | None, target: int) -> _AVLNode | None:
            nonlocal removed
            if node is None:
                return None
            if target < node.key:
                node.left = _del(node.left, target)
            elif target > node.key:
                node.right = _del(node.right, target)
            else:
                removed = True
                if node.left is None:
                    return node.right
                if node.right is None:
                    return node.left
                succ = _min_node(node.right)
                node.key = succ.key
                node.right = _del(node.right, succ.key)
            return _rebalance(node)

        self._root = _del(self._root, key)
        if removed:
            self._size -= 1
        return removed

    def contains(self, key: int) -> bool:
        curr = self._root
        while curr is not None:
            if key == curr.key:
                return True
            curr = curr.left if key < curr.key else curr.right
        return False

    def inorder(self) -> list[int]:
        out: list[int] = []

        def _walk(node: _AVLNode | None) -> None:
            if node is not None:
                _walk(node.left)
                out.append(node.key)
                _walk(node.right)

        _walk(self._root)
        return out

    def height(self) -> int:
        return _h(self._root)

    def is_balanced(self) -> bool:
        def _check(node: _AVLNode | None, lo: int | None, hi: int | None) -> tuple[bool, int]:
            if node is None:
                return True, 0
            if (lo is not None and node.key <= lo) or (hi is not None and node.key >= hi):
                return False, 0
            lok, lh = _check(node.left, lo, node.key)
            rok, rh = _check(node.right, node.key, hi)
            ok = lok and rok and abs(lh - rh) <= 1 and node.height == 1 + max(lh, rh)
            return ok, 1 + max(lh, rh)

        return _check(self._root, None, None)[0]

    def __len__(self) -> int:
        return self._size


def run_experiment() -> dict:
    tree = AVLTree(range(1, 64))
    h_before = tree.height()
    for k in (16, 32, 48, 8, 24):
        tree.delete(k)
    return build_result(
        task_id="DS-009",
        title=str(EXPERIMENT_META["title"]),
        parameters={"inserted_ascending": 63, "deleted": 5},
        metrics={
            "height_before_delete": h_before,
            "height_after_delete": tree.height(),
            "is_balanced": tree.is_balanced(),
            "remaining_keys": len(tree),
        },
        observations=[
            "Ascending insertion collapsed to balanced height 6 instead of degenerate height 63.",
            "All BST ordering and balance-factor invariants held after interleaved deletions.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
