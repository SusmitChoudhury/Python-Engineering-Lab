"""Compressed Radix Tree (Patricia Trie) merging single-child edges into string labels."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DS-023",
    "title": "Compressed Radix Tree",
    "category": "data_structures",
    "problem_statement": (
        "Reduce node count and pointer chasing relative to a plain character Trie when storing "
        "keys that share long common prefixes."
    ),
    "explanation": (
        "Each edge stores a maximal non-empty substring label instead of one character. "
        "Insertion walks matching prefixes and splits an edge only at the first mismatching "
        "character, yielding at most 2n - 1 nodes for n distinct keys."
    ),
    "time_complexity": "insert/search/starts_with O(m) where m is key length",
    "space_complexity": "O(n) nodes plus total unique edge label characters",
    "applications": [
        "HTTP router path-parameter dispatch tables",
        "IPv4/IPv6 CIDR longest-prefix matching",
        "Memory-efficient prefix dictionaries",
    ],
    "limitations": [
        "Edge splitting adds slightly more branching logic than character-level tries.",
        "This implementation focuses on insert, lookup, and prefix enumeration (no delete merge).",
    ],
    "example_input": "insert ['romane','romanus','romulus','rubens','ruber']",
    "example_output": "node_count < total_chars, prefix('rom')=['romane','romanus','romulus']",
}


class _RadixNode:
    __slots__ = ("children", "is_end")

    def __init__(self) -> None:
        self.children: dict[str, _RadixNode] = {}
        self.is_end = False


def _lcp_len(a: str, b: str) -> int:
    limit = min(len(a), len(b))
    i = 0
    while i < limit and a[i] == b[i]:
        i += 1
    return i


class RadixTree:
    """Path-compressed prefix tree (Patricia trie) for strings."""

    def __init__(self) -> None:
        self._root = _RadixNode()
        self._size = 0

    def insert(self, word: str) -> None:
        node = self._root
        rem = word
        while rem:
            matched = False
            for label, child in list(node.children.items()):
                common = _lcp_len(rem, label)
                if common == 0:
                    continue
                matched = True
                if common == len(label):
                    node = child
                    rem = rem[common:]
                else:
                    split = _RadixNode()
                    del node.children[label]
                    node.children[label[:common]] = split
                    split.children[label[common:]] = child
                    node = split
                    rem = rem[common:]
                break
            if not matched:
                leaf = _RadixNode()
                leaf.is_end = True
                node.children[rem] = leaf
                self._size += 1
                return
        if not node.is_end:
            node.is_end = True
            self._size += 1

    def search(self, word: str) -> bool:
        node = self._root
        rem = word
        while rem:
            for label, child in node.children.items():
                if rem.startswith(label):
                    node = child
                    rem = rem[len(label) :]
                    break
            else:
                return False
        return node.is_end

    def prefix_search(self, prefix: str) -> list[str]:
        node = self._root
        rem = prefix
        built = ""
        while rem:
            for label, child in node.children.items():
                common = _lcp_len(rem, label)
                if common == 0:
                    continue
                if common == len(label):
                    built += label
                    node = child
                    rem = rem[common:]
                    break
                if common == len(rem):
                    return self._collect(child, built + label)
                return []
            else:
                return []
        return self._collect(node, built)

    def _collect(self, node: _RadixNode, acc: str) -> list[str]:
        out: list[str] = []
        if node.is_end:
            out.append(acc)
        for label in sorted(node.children):
            out.extend(self._collect(node.children[label], acc + label))
        return out

    def node_count(self) -> int:
        count = 1
        stack = [self._root]
        while stack:
            curr = stack.pop()
            count += len(curr.children)
            stack.extend(curr.children.values())
        return count

    def __len__(self) -> int:
        return self._size


def run_experiment() -> dict:
    words = ["romane", "romanus", "romulus", "rubens", "ruber", "rubicon", "rubicundus"]
    rt = RadixTree()
    for w in words:
        rt.insert(w)
    rom = rt.prefix_search("rom")
    return build_result(
        task_id="DS-023",
        title=str(EXPERIMENT_META["title"]),
        parameters={"words_inserted": len(words), "total_characters": sum(len(w) for w in words)},
        metrics={
            "node_count": rt.node_count(),
            "rom_matches": rom,
            "contains_rubicon": rt.search("rubicon"),
            "contains_rubic": rt.search("rubic"),
        },
        observations=[
            "Edge compression kept node count dramatically lower than total character count.",
            "Prefix search matched partial edge labels without splitting stored nodes.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
