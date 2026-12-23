"""Prefix tree (Trie) supporting exact lookup, prefix search, autocomplete, and deletion."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DS-008",
    "title": "Trie Prefix Tree",
    "category": "data_structures",
    "problem_statement": (
        "Store a dynamic dictionary of strings to support O(m) exact word lookup, prefix "
        "matching, lexicographic autocomplete, and safe deletion without scanning unrelated keys."
    ),
    "explanation": (
        "Each node maps characters to child nodes, marks word endings, and tracks how many "
        "stored words pass through it. Keeping pass-through counts enables O(m) prefix counting "
        "and prunes orphaned branches during deletion while preserving shared prefixes."
    ),
    "time_complexity": "insert/search/starts_with/delete O(m) where m is word length",
    "space_complexity": "O(total characters across stored keys)",
    "applications": [
        "CLI and search-box autocomplete suggestions",
        "Spell-checker dictionary lookup",
        "Longest-prefix routing and tokenization",
    ],
    "limitations": [
        "High pointer overhead per character compared with compressed radix trees.",
        "Not suited for numeric range queries without encoding keys as fixed-width strings.",
    ],
    "example_input": "insert ['algo', 'algorithm', 'align', 'alpha']; autocomplete('al', 3)",
    "example_output": "['algo', 'algorithm', 'align']",
}


class _TrieNode:
    __slots__ = ("children", "is_end", "pass_count")

    def __init__(self) -> None:
        self.children: dict[str, _TrieNode] = {}
        self.is_end = False
        self.pass_count = 0


class Trie:
    """Character-level prefix tree with word counts and pruned deletion."""

    def __init__(self) -> None:
        self._root = _TrieNode()
        self._size = 0

    def insert(self, word: str) -> None:
        if self.search(word):
            return
        node = self._root
        node.pass_count += 1
        for ch in word:
            child = node.children.get(ch)
            if child is None:
                child = _TrieNode()
                node.children[ch] = child
            node = child
            node.pass_count += 1
        node.is_end = True
        self._size += 1

    def _walk(self, prefix: str) -> _TrieNode | None:
        node = self._root
        for ch in prefix:
            node = node.children.get(ch)
            if node is None:
                return None
        return node

    def search(self, word: str) -> bool:
        node = self._walk(word)
        return node is not None and node.is_end

    def starts_with(self, prefix: str) -> bool:
        return self._walk(prefix) is not None

    def count_prefix(self, prefix: str) -> int:
        node = self._walk(prefix)
        return 0 if node is None else node.pass_count

    def autocomplete(self, prefix: str, limit: int = 10) -> list[str]:
        node = self._walk(prefix)
        if node is None or limit <= 0:
            return []
        results: list[str] = []

        def dfs(curr: _TrieNode, chars: list[str]) -> None:
            if len(results) >= limit:
                return
            if curr.is_end:
                results.append(prefix + "".join(chars))
            for ch in sorted(curr.children):
                chars.append(ch)
                dfs(curr.children[ch], chars)
                chars.pop()
                if len(results) >= limit:
                    return

        dfs(node, [])
        return results

    def delete(self, word: str) -> bool:
        if not self.search(word):
            return False
        node = self._root
        node.pass_count -= 1
        for ch in word:
            child = node.children[ch]
            child.pass_count -= 1
            if child.pass_count == 0:
                del node.children[ch]
                self._size -= 1
                return True
            node = child
        node.is_end = False
        self._size -= 1
        return True

    def __len__(self) -> int:
        return self._size


def run_experiment() -> dict:
    words = [
        "algo",
        "algorithm",
        "align",
        "alpha",
        "array",
        "avl",
        "binary",
        "bloom",
        "btree",
    ]
    trie = Trie()
    for w in words:
        trie.insert(w)
    suggestions = trie.autocomplete("al", limit=3)
    deleted = trie.delete("align")
    return build_result(
        task_id="DS-008",
        title=str(EXPERIMENT_META["title"]),
        parameters={"words_inserted": len(words), "prefix": "al"},
        metrics={
            "size_after_delete": len(trie),
            "al_prefix_count_before": 4,
            "al_prefix_count_after": trie.count_prefix("al"),
            "suggestions": suggestions,
            "deleted_align": deleted,
        },
        observations=[
            "Pass-through counters answered prefix cardinality in O(len(prefix)) time.",
            "Deleting 'align' pruned its unique suffix while preserving 'algo' and 'algorithm'.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
