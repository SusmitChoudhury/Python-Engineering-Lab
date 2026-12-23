"""TTL-based ephemeral service discovery registry."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-019",
    "title": "Ephemeral Service Registry",
    "category": "systems_networking",
    "problem_statement": (
        "Register service instances with lease TTLs, renew heartbeats, deregister cleanly, "
        "and return only live endpoints matching optional metadata tags."
    ),
    "explanation": (
        "Each registered instance stores (host, port, expires_at, tags). Heartbeats extend "
        "expires_at = now + ttl. Discovery filters out expired leases lazily and returns "
        "sorted endpoint addresses for deterministic client views."
    ),
    "time_complexity": "O(1) register/heartbeat; O(n) discover per service",
    "space_complexity": "O(total registered instances)",
    "applications": [
        "Microservice control planes (Consul/etcd lease concepts)",
        "Dynamic sidecar upstream discovery",
        "Canary or zone-aware routing tag filters",
    ],
    "limitations": [
        "In-memory single-node registry without Raft consensus or watch streaming.",
        "Uses caller-supplied logical timestamps rather than wall-clock sockets.",
    ],
    "example_input": "register auth-1 (ttl=10), auth-2 (ttl=10), renew auth-1@8, discover@12",
    "example_output": "['auth-1'] live; auth-2 expired automatically",
}


@dataclass
class ServiceInstance:
    service: str
    instance_id: str
    endpoint: str
    expires_at: float
    tags: frozenset[str]


class ServiceRegistry:
    """In-memory ephemeral service registry with lease TTLs and tag filtering."""

    def __init__(self) -> None:
        self._services: dict[str, dict[str, ServiceInstance]] = {}

    def register(
        self,
        service: str,
        instance_id: str,
        endpoint: str,
        *,
        ttl: float,
        now: float,
        tags: set[str] | None = None,
    ) -> None:
        if ttl <= 0:
            raise ValueError("ttl must be positive")
        bucket = self._services.setdefault(service, {})
        bucket[instance_id] = ServiceInstance(
            service=service,
            instance_id=instance_id,
            endpoint=endpoint,
            expires_at=now + ttl,
            tags=frozenset(tags or ()),
        )

    def heartbeat(self, service: str, instance_id: str, *, ttl: float, now: float) -> bool:
        inst = self._services.get(service, {}).get(instance_id)
        if inst is None or inst.expires_at <= now:
            return False
        inst.expires_at = now + ttl
        return True

    def deregister(self, service: str, instance_id: str) -> None:
        self._services.get(service, {}).pop(instance_id, None)

    def discover(
        self, service: str, *, now: float, required_tag: str | None = None
    ) -> list[str]:
        bucket = self._services.get(service, {})
        expired = [iid for iid, inst in bucket.items() if inst.expires_at <= now]
        for iid in expired:
            del bucket[iid]
        matches = [
            inst.endpoint
            for inst in bucket.values()
            if required_tag is None or required_tag in inst.tags
        ]
        return sorted(matches)


def run_experiment() -> dict[str, Any]:
    reg = ServiceRegistry()
    reg.register("auth", "a1", "10.0.1.1:8080", ttl=10.0, now=0.0, tags={"zone-a", "canary"})
    reg.register("auth", "a2", "10.0.1.2:8080", ttl=10.0, now=0.0, tags={"zone-b"})
    reg.register("auth", "a3", "10.0.1.3:8080", ttl=10.0, now=0.0, tags={"zone-a"})
    renewed = reg.heartbeat("auth", "a1", ttl=10.0, now=8.0)
    live_at_12 = reg.discover("auth", now=12.0)
    canary_at_5 = reg.discover("auth", now=5.0, required_tag="canary")
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"registered": 3, "ttl_sec": 10.0},
        metrics={
            "a1_renewed_at_8": renewed,
            "live_at_12": live_at_12,
            "canary_at_5": canary_at_5,
        },
        observations=[
            "Unrenewed leases a2 and a3 disappeared automatically once now >= expires_at.",
            "Tag filtering isolated the canary endpoint without mutating registry state.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
