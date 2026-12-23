"""Bounded reusable connection pool lifecycle simulator."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-013",
    "title": "Bounded Connection Pool",
    "category": "systems_networking",
    "problem_statement": (
        "Manage a fixed-capacity pool of reusable connections with checkout, return, "
        "unhealthy eviction, reuse accounting, and deterministic exhaustion handling."
    ),
    "explanation": (
        "Idle healthy connections live in a FIFO deque while active leases are tracked in a "
        "set. Acquire reuses an idle connection if available, opens a new one while total "
        "connections < max_size, or raises PoolExhaustedError. Release returns healthy "
        "handles to idle or destroys broken handles so capacity recovers cleanly."
    ),
    "time_complexity": "O(1) acquire and release",
    "space_complexity": "O(max_size) connection slots",
    "applications": [
        "Database client pools (PostgreSQL/MySQL)",
        "HTTP keep-alive upstream pools",
        "Worker resource leasing under strict memory caps",
    ],
    "limitations": [
        "Synchronous single-threaded simulator without blocking wait queues or timeouts.",
        "Does not perform live socket keepalive probes.",
    ],
    "example_input": "max_size=2, acquire x2, release x1, acquire x1, mark unhealthy release",
    "example_output": "reuses=1, evicted=1, peak_active=2",
}


class PoolExhaustedError(RuntimeError):
    """Raised when all pool slots are leased and max_size is reached."""


@dataclass
class PooledConnection:
    conn_id: int
    uses: int = 0
    healthy: bool = True


class ConnectionPool:
    """Bounded reusable connection pool tracking lifecycle metrics."""

    def __init__(self, max_size: int) -> None:
        if max_size <= 0:
            raise ValueError("max_size must be positive")
        self.max_size = max_size
        self._next_id = 1
        self._idle: deque[PooledConnection] = deque()
        self._active: dict[int, PooledConnection] = {}
        self.created = 0
        self.reused = 0
        self.evicted = 0
        self.peak_active = 0

    @property
    def total(self) -> int:
        return len(self._idle) + len(self._active)

    def acquire(self) -> PooledConnection:
        if self._idle:
            conn = self._idle.popleft()
            self.reused += 1
        elif self.total < self.max_size:
            conn = PooledConnection(conn_id=self._next_id)
            self._next_id += 1
            self.created += 1
        else:
            raise PoolExhaustedError(f"Connection pool exhausted (max_size={self.max_size})")
        conn.uses += 1
        self._active[conn.conn_id] = conn
        self.peak_active = max(self.peak_active, len(self._active))
        return conn

    def release(self, conn: PooledConnection) -> None:
        if conn.conn_id not in self._active:
            raise ValueError(f"Connection {conn.conn_id} is not currently leased")
        del self._active[conn.conn_id]
        if conn.healthy:
            self._idle.append(conn)
        else:
            self.evicted += 1


def run_experiment() -> dict[str, Any]:
    pool = ConnectionPool(max_size=2)
    c1 = pool.acquire()
    c2 = pool.acquire()
    exhausted_hit = False
    try:
        pool.acquire()
    except PoolExhaustedError:
        exhausted_hit = True
    pool.release(c1)
    c3 = pool.acquire()
    c2.healthy = False
    pool.release(c2)
    c4 = pool.acquire()
    pool.release(c3)
    pool.release(c4)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"max_size": 2},
        metrics={
            "created": pool.created,
            "reused": pool.reused,
            "evicted": pool.evicted,
            "peak_active": pool.peak_active,
            "exhausted_triggered": exhausted_hit,
            "idle_at_end": len(pool._idle),
        },
        observations=[
            "Releasing c1 allowed c3 to reuse the same handle without opening a third slot.",
            "Evicting unhealthy c2 freed capacity so c4 could be created safely.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
