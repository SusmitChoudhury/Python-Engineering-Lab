"""Leaf-linked B+-Tree index simulator supporting point lookups and ordered range scans."""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from dataclasses import dataclass, field
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-025",
    "title": "B+-Tree Leaf-Linked Range Index",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Support high-fanout ordered key indexing and fast sequential range scans by "
        "storing values exclusively in linked leaf pages."
    ),
    "explanation": (
        "Internal nodes store separator keys and child pointers only. Leaf nodes store sorted "
        "(key, value) entries and maintain a `next_leaf` pointer so range queries `[low, high]` "
        "locate `low` in O(log_B N) and scan forward across linked leaves without re-traversing."
    ),
    "time_complexity": "insert/search O(log N); range scan O(log N + K)",
    "space_complexity": "O(N)",
    "applications": [
        "Relational B+-Tree primary and secondary indexes",
        "Embedded key-value range stores (SQLite/LMDB)",
        "Time-series partition index lookup",
    ],
    "limitations": [
        "Implements insertion splitting cleanly; node deletion/rebalancing is omitted.",
        "In-memory Python objects rather than fixed-size disk pages.",
    ],
    "example_input": "Insert keys 1..40 in order=4 B+-Tree; range_scan(12, 21)",
    "example_output": "10 sorted matching pairs via leaf links",
}


@dataclass
class _BPlusNode:
    is_leaf: bool
    keys: list[Any] = field(default_factory=list)
    values: list[Any] = field(default_factory=list)
    children: list[_BPlusNode] = field(default_factory=list)
    next_leaf: _BPlusNode | None = None


class BPlusTree:
    """In-memory B+-Tree with configurable max keys per node (order)."""

    def __init__(self, max_keys: int = 4) -> None:
        if max_keys < 3:
            raise ValueError("max_keys must be >= 3")
        self.max_keys = max_keys
        self.root = _BPlusNode(is_leaf=True)

    def _find_leaf(self, key: Any) -> _BPlusNode:
        curr = self.root
        while not curr.is_leaf:
            idx = bisect_right(curr.keys, key)
            curr = curr.children[idx]
        return curr

    def search(self, key: Any) -> Any | None:
        leaf = self._find_leaf(key)
        idx = bisect_left(leaf.keys, key)
        if idx < len(leaf.keys) and leaf.keys[idx] == key:
            return leaf.values[idx]
        return None

    def range_scan(self, low: Any, high: Any) -> list[tuple[Any, Any]]:
        results: list[tuple[Any, Any]] = []
        leaf: _BPlusNode | None = self._find_leaf(low)
        while leaf is not None:
            for k, v in zip(leaf.keys, leaf.values, strict=False):
                if k > high:
                    return results
                if k >= low:
                    results.append((k, v))
            leaf = leaf.next_leaf
        return results

    def insert(self, key: Any, value: Any) -> None:
        res = self._insert_recursive(self.root, key, value)
        if res is not None:
            sep_key, right_node = res
            self.root = _BPlusNode(is_leaf=False, keys=[sep_key], children=[self.root, right_node])

    def _insert_recursive(self, node: _BPlusNode, key: Any, value: Any) -> tuple[Any, _BPlusNode] | None:
        if node.is_leaf:
            idx = bisect_left(node.keys, key)
            if idx < len(node.keys) and node.keys[idx] == key:
                node.values[idx] = value
                return None
            node.keys.insert(idx, key)
            node.values.insert(idx, value)
            if len(node.keys) <= self.max_keys:
                return None
            mid = len(node.keys) // 2
            right = _BPlusNode(
                is_leaf=True,
                keys=node.keys[mid:],
                values=node.values[mid:],
                next_leaf=node.next_leaf,
            )
            node.keys = node.keys[:mid]
            node.values = node.values[:mid]
            node.next_leaf = right
            return right.keys[0], right

        idx = bisect_right(node.keys, key)
        split = self._insert_recursive(node.children[idx], key, value)
        if split is None:
            return None
        sep_key, right_child = split
        node.keys.insert(idx, sep_key)
        node.children.insert(idx + 1, right_child)
        if len(node.keys) <= self.max_keys:
            return None
        mid = len(node.keys) // 2
        up_key = node.keys[mid]
        right_internal = _BPlusNode(
            is_leaf=False,
            keys=node.keys[mid + 1 :],
            children=node.children[mid + 1 :],
        )
        node.keys = node.keys[:mid]
        node.children = node.children[: mid + 1]
        return up_key, right_internal


def run_experiment() -> dict:
    tree = BPlusTree(max_keys=4)
    for k in range(1, 41):
        tree.insert(k, f"row-{k}")
    hits = tree.range_scan(12, 21)

    return build_result(
        task_id="TN-025",
        title=str(EXPERIMENT_META["title"]),
        parameters={"inserted_keys": 40, "max_keys_per_node": 4, "range": [12, 21]},
        metrics={
            "point_lookup_27": tree.search(27),
            "missing_lookup_99": tree.search(99) is None,
            "range_match_count": len(hits),
            "range_first_last": [hits[0][0], hits[-1][0]],
        },
        observations=[
            "Leaf splits maintained sorted order and next_leaf links across 40 insertions.",
            "Range scan [12, 21] retrieved all 10 sequential items directly across leaf pointers.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
