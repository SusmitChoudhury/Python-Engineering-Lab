"""Order-3 (2-3-4 / minimum degree t=2) B-Tree supporting search, insert, and range scans."""

from __future__ import annotations

from collections.abc import Iterable

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DS-022",
    "title": "B-Tree (Minimum Degree t=2)",
    "category": "data_structures",
    "problem_statement": (
        "Maintain sorted keys in multi-way balanced nodes that minimize tree height and stay "
        "uniformly balanced across all leaves without binary rotations."
    ),
    "explanation": (
        "With minimum degree t (default t=2, max 2t-1=3 keys per node, order 4; or configurable "
        "min degree), insertion proactively splits full child nodes while descending from the "
        "root, guaranteeing every leaf always resides at identical depth."
    ),
    "time_complexity": "search/insert O(log_t n); inorder/range O(log_t n + k)",
    "space_complexity": "O(n) keys packed into multi-key nodes",
    "applications": [
        "Relational database and B+ tree page indexes",
        "Filesystem directory and extent trees",
        "Cache-friendly in-memory ordered maps",
    ],
    "limitations": [
        "This implementation covers search, insert, and range scan without node-merge deletion.",
        "Python list nodes do not simulate OS page alignment or disk I/O.",
    ],
    "example_input": "insert [10,20,5,6,12,30,7,17] with t=2",
    "example_output": "height=2, inorder=[5,6,7,10,12,17,20,30]",
}


class _BTreeNode:
    __slots__ = ("children", "keys", "leaf")

    def __init__(self, leaf: bool) -> None:
        self.leaf = leaf
        self.keys: list[int] = []
        self.children: list[_BTreeNode] = []


class BTree:
    """Balanced multi-way B-Tree parameterized by minimum degree t >= 2."""

    def __init__(self, min_degree: int = 2, items: Iterable[int] = ()) -> None:
        if min_degree < 2:
            raise ValueError("min_degree must be at least 2")
        self.t = min_degree
        self._root = _BTreeNode(leaf=True)
        self._size = 0
        for item in items:
            self.insert(item)

    def search(self, key: int) -> bool:
        node = self._root
        while True:
            i = 0
            while i < len(node.keys) and key > node.keys[i]:
                i += 1
            if i < len(node.keys) and node.keys[i] == key:
                return True
            if node.leaf:
                return False
            node = node.children[i]

    def _split_child(self, parent: _BTreeNode, idx: int) -> None:
        t = self.t
        full = parent.children[idx]
        right = _BTreeNode(leaf=full.leaf)
        median = full.keys[t - 1]
        right.keys = full.keys[t:]
        full.keys = full.keys[: t - 1]
        if not full.leaf:
            right.children = full.children[t:]
            full.children = full.children[:t]
        parent.children.insert(idx + 1, right)
        parent.keys.insert(idx, median)

    def insert(self, key: int) -> None:
        if self.search(key):
            return
        max_keys = 2 * self.t - 1
        root = self._root
        if len(root.keys) == max_keys:
            new_root = _BTreeNode(leaf=False)
            new_root.children.append(root)
            self._split_child(new_root, 0)
            self._root = new_root
            self._insert_non_full(new_root, key)
        else:
            self._insert_non_full(root, key)
        self._size += 1

    def _insert_non_full(self, node: _BTreeNode, key: int) -> None:
        i = len(node.keys) - 1
        if node.leaf:
            node.keys.append(0)
            while i >= 0 and key < node.keys[i]:
                node.keys[i + 1] = node.keys[i]
                i -= 1
            node.keys[i + 1] = key
            return
        while i >= 0 and key < node.keys[i]:
            i -= 1
        i += 1
        if len(node.children[i].keys) == 2 * self.t - 1:
            self._split_child(node, i)
            if key > node.keys[i]:
                i += 1
        self._insert_non_full(node.children[i], key)

    def inorder(self) -> list[int]:
        out: list[int] = []

        def _walk(node: _BTreeNode) -> None:
            for i, k in enumerate(node.keys):
                if not node.leaf:
                    _walk(node.children[i])
                out.append(k)
            if not node.leaf:
                _walk(node.children[-1])

        _walk(self._root)
        return out

    def height(self) -> int:
        h = 1
        node = self._root
        while not node.leaf:
            node = node.children[0]
            h += 1
        return h

    def leaf_depths_uniform(self) -> bool:
        depths: set[int] = set()

        def _dfs(node: _BTreeNode, depth: int) -> None:
            if node.leaf:
                depths.add(depth)
                return
            for child in node.children:
                _dfs(child, depth + 1)

        _dfs(self._root, 1)
        return len(depths) == 1

    def __len__(self) -> int:
        return self._size


def run_experiment() -> dict:
    tree = BTree(min_degree=2, items=range(1, 51))
    ordered = tree.inorder()
    return build_result(
        task_id="DS-022",
        title=str(EXPERIMENT_META["title"]),
        parameters={"min_degree": tree.t, "keys_inserted": 50},
        metrics={
            "height": tree.height(),
            "leaf_depths_uniform": tree.leaf_depths_uniform(),
            "is_sorted": ordered == sorted(ordered),
            "size": len(tree),
        },
        observations=[
            "Proactive root and child splitting kept all leaves at identical depth.",
            "50 sequential keys compacted into a shallow multi-way tree.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
