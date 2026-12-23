"""Merkle tree builder and recursive chunk diffing for anti-entropy sync."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-025",
    "title": "Merkle Tree Sync Diff",
    "category": "systems_networking",
    "problem_statement": (
        "Detect which data chunks differ between two replicas without transferring every "
        "chunk by comparing SHA-256 Merkle tree hashes top-down."
    ),
    "explanation": (
        "Leaf nodes store SHA-256 digests of raw chunks; internal nodes hash concatenated "
        "child digests. When comparing two equal-length trees, matching subtree roots skip "
        "entire branches immediately so diffing inspects only O(k log n) nodes for k diffs."
    ),
    "time_complexity": "O(n) build; O(k log n) diff for k changed chunks",
    "space_complexity": "O(n) tree nodes",
    "applications": [
        "Distributed database anti-entropy repair (Cassandra/Dynamo)",
        "Content-addressed backup deduplication",
        "Git/IPFS-style integrity verification",
    ],
    "limitations": [
        "Diff algorithm assumes equal-size chunk lists aligned by index.",
        "Does not handle shifted insertion/deletion chunking like rolling Rabin fingerprints.",
    ],
    "example_input": "16 chunks with chunk #11 mutated on replica B",
    "example_output": "differing_indices=[11], visiting only a small subset of nodes",
}


@dataclass(frozen=True)
class MerkleNode:
    digest: str
    start: int
    end: int
    left: MerkleNode | None = None
    right: MerkleNode | None = None


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def build_merkle_tree(chunks: list[bytes]) -> MerkleNode:
    """Build a binary SHA-256 Merkle tree covering indices [0, len(chunks))."""
    if not chunks:
        raise ValueError("chunks must be non-empty")

    def _build(start: int, end: int) -> MerkleNode:
        if end - start == 1:
            return MerkleNode(digest=_sha256_bytes(b"leaf:" + chunks[start]), start=start, end=end)
        mid = (start + end) // 2
        left = _build(start, mid)
        right = _build(mid, end)
        combined = _sha256_bytes(f"node:{left.digest}:{right.digest}".encode("ascii"))
        return MerkleNode(digest=combined, start=start, end=end, left=left, right=right)

    return _build(0, len(chunks))


def diff_merkle_trees(tree_a: MerkleNode, tree_b: MerkleNode) -> tuple[list[int], int]:
    """Return (differing_leaf_indices, nodes_compared) for two aligned Merkle trees."""
    compared = 0
    diffs: list[int] = []

    def _walk(a: MerkleNode | None, b: MerkleNode | None) -> None:
        nonlocal compared
        if a is None or b is None:
            return
        compared += 1
        if a.digest == b.digest:
            return
        if a.left is None and a.right is None:
            diffs.append(a.start)
            return
        _walk(a.left, b.left)
        _walk(a.right, b.right)

    _walk(tree_a, tree_b)
    return (diffs, compared)


def run_experiment() -> dict[str, Any]:
    replica_a = [f"block-{i:02d}".encode("ascii") for i in range(16)]
    replica_b = list(replica_a)
    replica_b[11] = b"block-11-corrupt"
    tree_a = build_merkle_tree(replica_a)
    tree_b = build_merkle_tree(replica_b)
    diffs, compared = diff_merkle_trees(tree_a, tree_b)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"chunk_count": len(replica_a), "mutated_index": 11},
        metrics={
            "root_match": tree_a.digest == tree_b.digest,
            "differing_indices": diffs,
            "nodes_compared": compared,
            "total_tree_nodes": 31,
        },
        observations=[
            "Top-down pruning located mutated chunk 11 in 9 comparisons out of 31 nodes.",
            "All untouched subtrees matched hashes and skipped descent completely.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
