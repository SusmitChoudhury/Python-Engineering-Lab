"""Rope binary tree for efficient string concatenation, indexing, and slicing."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DS-024",
    "title": "Rope String Data Structure",
    "category": "data_structures",
    "problem_statement": (
        "Avoid O(n) buffer copying on repeated concatenation, insertion, and splitting of large "
        "immutable text documents."
    ),
    "explanation": (
        "A Rope is a binary tree whose leaves hold bounded string chunks and whose internal "
        "nodes store the total length (weight) of their left subtree. Concatenation creates a "
        "new root in O(1), indexing descends by comparing index to weight, and split cuts along "
        "a single root-to-leaf path."
    ),
    "time_complexity": "concat O(1), index/split O(h) (~O(log n) when balanced), to_str O(n)",
    "space_complexity": "O(n) characters plus O(n / leaf_size) tree nodes",
    "applications": [
        "Code editors and large-document text buffers",
        "Incremental string assembly without quadratic reallocation",
        "Undoable structural text snapshots",
    ],
    "limitations": [
        "Unbalanced concatenation chains should periodically call rebalance().",
        "Small strings are faster as native Python str objects.",
    ],
    "example_input": "Rope('hello ').concat('world!').insert(6, 'fast ')",
    "example_output": "'hello fast world!'",
}


class _RopeNode:
    __slots__ = ("left", "right", "text", "total_len", "weight")

    def __init__(
        self,
        text: str | None = None,
        left: _RopeNode | None = None,
        right: _RopeNode | None = None,
    ) -> None:
        self.text = text
        self.left = left
        self.right = right
        if text is not None:
            self.weight = len(text)
            self.total_len = len(text)
        else:
            lw = left.total_len if left is not None else 0
            rw = right.total_len if right is not None else 0
            self.weight = lw
            self.total_len = lw + rw


class Rope:
    """Balanced-capable binary tree representation of immutable strings."""

    LEAF_SIZE = 16

    def __init__(self, text: str = "", _root: _RopeNode | None = None) -> None:
        self._root = _root if _root is not None else self._build(text)

    @classmethod
    def _build(cls, text: str) -> _RopeNode | None:
        if not text:
            return None
        if len(text) <= cls.LEAF_SIZE:
            return _RopeNode(text=text)
        mid = len(text) // 2
        return _RopeNode(left=cls._build(text[:mid]), right=cls._build(text[mid:]))

    def __len__(self) -> int:
        return 0 if self._root is None else self._root.total_len

    def concat(self, other: Rope | str) -> Rope:
        rhs = other if isinstance(other, Rope) else Rope(other)
        if self._root is None:
            return Rope(_root=rhs._root)
        if rhs._root is None:
            return Rope(_root=self._root)
        return Rope(_root=_RopeNode(left=self._root, right=rhs._root))

    def char_at(self, index: int) -> str:
        if not 0 <= index < len(self):
            raise IndexError(f"rope index {index} out of range")
        node = self._root
        idx = index
        while node is not None:
            if node.text is not None:
                return node.text[idx]
            if idx < node.weight:
                node = node.left
            else:
                idx -= node.weight
                node = node.right
        raise IndexError("corrupt rope")

    def _split_node(
        self, node: _RopeNode | None, index: int
    ) -> tuple[_RopeNode | None, _RopeNode | None]:
        if node is None:
            return None, None
        if index <= 0:
            return None, node
        if index >= node.total_len:
            return node, None
        if node.text is not None:
            return _RopeNode(text=node.text[:index]), _RopeNode(text=node.text[index:])
        if index < node.weight:
            ll, lr = self._split_node(node.left, index)
            right = _RopeNode(left=lr, right=node.right) if lr is not None else node.right
            return ll, right
        rl, rr = self._split_node(node.right, index - node.weight)
        left = _RopeNode(left=node.left, right=rl) if rl is not None else node.left
        return left, rr

    def split(self, index: int) -> tuple[Rope, Rope]:
        left, right = self._split_node(self._root, index)
        return Rope(_root=left), Rope(_root=right)

    def slice(self, start: int, end: int) -> str:
        _, tail = self.split(start)
        mid, _ = tail.split(max(0, end - start))
        return mid.to_str()

    def insert(self, index: int, text: str) -> Rope:
        left, right = self.split(index)
        return left.concat(text).concat(right)

    def rebalance(self) -> Rope:
        return Rope(self.to_str())

    def to_str(self) -> str:
        chunks: list[str] = []

        def _walk(node: _RopeNode | None) -> None:
            if node is None:
                return
            if node.text is not None:
                chunks.append(node.text)
            else:
                _walk(node.left)
                _walk(node.right)

        _walk(self._root)
        return "".join(chunks)


def run_experiment() -> dict:
    rope = Rope("The quick brown fox ")
    rope = rope.concat("jumps over the lazy dog.")
    edited = rope.insert(20, "effortlessly ")
    snippet = edited.slice(20, 32)
    balanced = edited.rebalance()
    return build_result(
        task_id="DS-024",
        title=str(EXPERIMENT_META["title"]),
        parameters={"insert_at": 20, "slice_range": [20, 32]},
        metrics={
            "final_length": len(balanced),
            "slice_snippet": snippet,
            "char_at_4": balanced.char_at(4),
            "full_text": balanced.to_str(),
        },
        observations=[
            "Concatenation and mid-string insertion reused unchanged leaf chunks.",
            "Rebalancing rebuilt a balanced tree over the same linearized text.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
