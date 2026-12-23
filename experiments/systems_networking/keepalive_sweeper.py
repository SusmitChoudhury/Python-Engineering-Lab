"""Idle connection TTL expiry sweeper backed by ordered recency."""

from __future__ import annotations

from collections import OrderedDict
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-018",
    "title": "Keepalive Idle Sweeper",
    "category": "systems_networking",
    "problem_statement": (
        "Track keep-alive connections and sweep those idle past a TTL threshold in time "
        "proportional only to the expired entries rather than scanning all open sockets."
    ),
    "explanation": (
        "Connections are kept in an OrderedDict sorted by last-activity timestamp. Each "
        "touch moves the connection to the tail in O(1); sweeping pops strictly from the "
        "head while (now - last_seen) >= ttl, stopping at the first live connection."
    ),
    "time_complexity": "O(1) touch; O(expired) sweep",
    "space_complexity": "O(n) active connections",
    "applications": [
        "HTTP/1.1 keep-alive connection managers",
        "WebSocket heartbeat timeout cleaners",
        "TCP NAT state table expiry",
    ],
    "limitations": [
        "Assumes touch timestamps arrive in monotonically non-decreasing order.",
        "Single-TTL policy; per-connection custom deadlines require a min-heap.",
    ],
    "example_input": "ttl=30.0, touch c1@0, c2@10, c1@20; sweep@35",
    "example_output": "expired=[], then sweep@45 expires ['c2']",
}


class KeepaliveSweeper:
    """Ordered recency tracker for O(expired) idle connection reaping."""

    def __init__(self, ttl: float) -> None:
        if ttl <= 0:
            raise ValueError("ttl must be positive")
        self.ttl = float(ttl)
        self._conns: OrderedDict[str, float] = OrderedDict()

    def touch(self, conn_id: str, now: float) -> None:
        if conn_id in self._conns:
            self._conns.move_to_end(conn_id)
        self._conns[conn_id] = now

    def close(self, conn_id: str) -> None:
        self._conns.pop(conn_id, None)

    def sweep(self, now: float) -> list[str]:
        expired: list[str] = []
        while self._conns:
            oldest_id, last_seen = next(iter(self._conns.items()))
            if now - last_seen < self.ttl:
                break
            self._conns.popitem(last=False)
            expired.append(oldest_id)
        return expired

    def active_ids(self) -> list[str]:
        return list(self._conns.keys())


def run_experiment() -> dict[str, Any]:
    sweeper = KeepaliveSweeper(ttl=30.0)
    sweeper.touch("c1", 0.0)
    sweeper.touch("c2", 5.0)
    sweeper.touch("c3", 12.0)
    sweeper.touch("c1", 20.0)
    sweep_36 = sweeper.sweep(36.0)
    sweep_45 = sweeper.sweep(45.0)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"ttl_sec": 30.0, "sweep_times": [36.0, 45.0]},
        metrics={
            "expired_at_36": sweep_36,
            "expired_at_45": sweep_45,
            "remaining_active": sweeper.active_ids(),
        },
        observations=[
            "Refreshing c1 at t=20 moved it behind c2 and c3 so it survived both sweeps.",
            "Head-of-queue expiry stopped early without scanning healthy tail connections.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
