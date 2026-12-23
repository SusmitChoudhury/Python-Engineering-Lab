"""Consistent hash ring with virtual nodes for minimal key remapping."""

from __future__ import annotations

import bisect
import hashlib
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-007",
    "title": "Consistent Hash Ring",
    "category": "systems_networking",
    "problem_statement": (
        "Distribute keys across dynamic storage nodes using a consistent hash ring with "
        "virtual nodes so adding or removing a node remaps only ~1/N of existing keys."
    ),
    "explanation": (
        "Each physical node is hashed with vnode replicas onto a 32-bit ring sorted in an "
        "array. Lookup hashes the key and uses binary search (bisect_right) wrapping around "
        "index 0. Virtual nodes reduce variance in key ownership across shards."
    ),
    "time_complexity": "O(V log (N*V)) add/remove; O(log (N*V)) lookup",
    "space_complexity": "O(N * V) ring entries",
    "applications": [
        "Distributed cache partitioning (Memcached/Redis style)",
        "Stateless sharded storage routing",
        "Sticky session affinity across proxy pools",
    ],
    "limitations": [
        "Uses SHA-256 truncation rather than a non-cryptographic high-speed hash like xxHash.",
        "Does not track node weights or rack-aware replica placement.",
    ],
    "example_input": "nodes=['n1','n2','n3'], vnodes=100, keys=2000",
    "example_output": "remapped_fraction ~ 0.25 after adding 'n4'",
}


def _hash32(value: str) -> int:
    return int.from_bytes(hashlib.sha256(value.encode("utf-8")).digest()[:4], "big")


class ConsistentHashRing:
    """Sorted consistent hash ring with configurable virtual nodes per physical node."""

    def __init__(self, nodes: list[str] | None = None, vnodes: int = 100) -> None:
        if vnodes <= 0:
            raise ValueError("vnodes must be positive")
        self.vnodes = vnodes
        self._positions: list[int] = []
        self._ring: dict[int, str] = {}
        self._nodes: set[str] = set()
        for node in nodes or []:
            self.add_node(node)

    def add_node(self, node: str) -> None:
        if node in self._nodes:
            return
        self._nodes.add(node)
        for idx in range(self.vnodes):
            pos = _hash32(f"{node}#vn{idx}")
            while pos in self._ring:
                pos = (pos + 1) & 0xFFFFFFFF
            self._ring[pos] = node
            bisect.insort(self._positions, pos)

    def remove_node(self, node: str) -> None:
        if node not in self._nodes:
            return
        self._nodes.remove(node)
        self._positions = [p for p in self._positions if self._ring[p] != node]
        self._ring = {p: n for p, n in self._ring.items() if n != node}

    def get_node(self, key: str) -> str:
        if not self._positions:
            raise LookupError("Hash ring has no nodes")
        pos = _hash32(key)
        idx = bisect.bisect_right(self._positions, pos)
        if idx == len(self._positions):
            idx = 0
        return self._ring[self._positions[idx]]


def run_experiment() -> dict[str, Any]:
    ring = ConsistentHashRing(["node-a", "node-b", "node-c"], vnodes=100)
    keys = [f"user:{i}" for i in range(1200)]
    before = {k: ring.get_node(k) for k in keys}
    ring.add_node("node-d")
    after = {k: ring.get_node(k) for k in keys}
    moved = sum(1 for k in keys if before[k] != after[k])
    counts: dict[str, int] = {}
    for owner in after.values():
        counts[owner] = counts.get(owner, 0) + 1
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"initial_nodes": 3, "vnodes": 100, "keys": len(keys)},
        metrics={
            "keys_moved_on_add": moved,
            "remapped_fraction": round(moved / len(keys), 4),
            "ideal_fraction": 0.25,
            "load_distribution": counts,
        },
        observations=[
            f"Adding node-d moved {moved}/{len(keys)} keys, closely matching the 1/4 ideal.",
            "100 virtual nodes kept shard load balanced without full rehashing.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
