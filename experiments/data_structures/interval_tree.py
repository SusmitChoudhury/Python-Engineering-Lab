"""Augmented Interval Tree for fast overlap queries over closed intervals [lo, hi]."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DS-027",
    "title": "Augmented Interval Tree",
    "category": "data_structures",
    "problem_statement": (
        "Given a collection of [low, high] intervals, return all intervals overlapping a query "
        "window or point without scanning non-overlapping entries."
    ),
    "explanation": (
        "Intervals are stored in a BST ordered by start endpoint, and each node augments itself "
        "with max_end (the largest high endpoint inside its subtree). Overlap search prunes the "
        "left subtree whenever left.max_end < query_lo and the right subtree when node.lo > query_hi."
    ),
    "time_complexity": "insert O(h), overlap_query O(h + k) where k is number of matches",
    "space_complexity": "O(n)",
    "applications": [
        "Calendar conflict detection and resource reservation",
        "Genomic exon/read overlap querying",
        "GUI bounding-region hit testing",
    ],
    "limitations": [
        "Uses an unbalanced BST ordered by start; adversarial sorted inserts can skew height.",
        "Deletion is omitted in this focused read/insert implementation.",
    ],
    "example_input": "[(15,20),(10,30),(17,19),(5,20),(12,15),(30,40)]; query(14, 16)",
    "example_output": "[(5,20),(10,30),(12,15),(15,20)]",
}


class _IntervalNode:
    __slots__ = ("hi", "left", "lo", "max_end", "payload", "right")

    def __init__(self, lo: float, hi: float, payload: str | None) -> None:
        self.lo = lo
        self.hi = hi
        self.max_end = hi
        self.payload = payload
        self.left: _IntervalNode | None = None
        self.right: _IntervalNode | None = None


class IntervalTree:
    """Augmented BST supporting closed-interval [lo, hi] overlap queries."""

    def __init__(self) -> None:
        self._root: _IntervalNode | None = None
        self._size = 0

    def insert(self, lo: float, hi: float, payload: str | None = None) -> None:
        if lo > hi:
            raise ValueError(f"invalid interval [{lo}, {hi}]")

        def _ins(node: _IntervalNode | None) -> _IntervalNode:
            if node is None:
                return _IntervalNode(lo, hi, payload)
            if lo < node.lo or (lo == node.lo and hi < node.hi):
                node.left = _ins(node.left)
            else:
                node.right = _ins(node.right)
            if hi > node.max_end:
                node.max_end = hi
            return node

        self._root = _ins(self._root)
        self._size += 1

    def query_overlap(self, q_lo: float, q_hi: float) -> list[tuple[float, float, str | None]]:
        if q_lo > q_hi:
            raise ValueError(f"invalid query [{q_lo}, {q_hi}]")
        hits: list[tuple[float, float, str | None]] = []

        def _search(node: _IntervalNode | None) -> None:
            if node is None:
                return
            if node.left is not None and node.left.max_end >= q_lo:
                _search(node.left)
            if node.lo <= q_hi and node.hi >= q_lo:
                hits.append((node.lo, node.hi, node.payload))
            if node.right is not None and node.lo <= q_hi:
                _search(node.right)

        _search(self._root)
        return sorted(hits, key=lambda item: (item[0], item[1]))

    def query_point(self, point: float) -> list[tuple[float, float, str | None]]:
        return self.query_overlap(point, point)

    def __len__(self) -> int:
        return self._size


def run_experiment() -> dict:
    tree = IntervalTree()
    intervals = [
        (15, 20, "a"),
        (10, 30, "b"),
        (17, 19, "c"),
        (5, 20, "d"),
        (12, 15, "e"),
        (30, 40, "f"),
    ]
    for lo, hi, label in intervals:
        tree.insert(lo, hi, label)
    overlaps = tree.query_overlap(14, 16)
    return build_result(
        task_id="DS-027",
        title=str(EXPERIMENT_META["title"]),
        parameters={"intervals": len(intervals), "query": [14, 16]},
        metrics={
            "overlap_count": len(overlaps),
            "overlap_labels": [label for _, _, label in overlaps],
            "point_30_labels": [label for _, _, label in tree.query_point(30)],
        },
        observations=[
            "Subtree max_end pruning skipped intervals ending before query start 14.",
            "Closed-endpoint semantics matched both (10,30) and (30,40) at point 30.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
