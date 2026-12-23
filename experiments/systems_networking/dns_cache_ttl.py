"""DNS resolver cache with positive and negative (NXDOMAIN) TTL entries."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-031",
    "title": "DNS TTL Resolver Cache",
    "category": "systems_networking",
    "problem_statement": (
        "Cache both positive DNS answers and negative NXDOMAIN responses with bounded TTLs "
        "to minimize redundant upstream queries while honoring expiration windows."
    ),
    "explanation": (
        "Entries are keyed by (lowercased_qname, uppercased_qtype). Positive records honor "
        "min(ttl, max_ttl); negative records honor min(ttl, negative_ttl) per RFC 2308 so "
        "missing domains do not hammer authoritative nameservers."
    ),
    "time_complexity": "O(1) get and set per cache lookup",
    "space_complexity": "O(n) cached resource records",
    "applications": [
        "Local stub resolvers and service mesh DNS caches",
        "Crawler hostname resolution caching",
        "Preventing NXDOMAIN amplification floods",
    ],
    "limitations": [
        "No LRU eviction cap or background prefetch refresh.",
        "Does not track DNSSEC signatures or CNAME chain invalidation.",
    ],
    "example_input": "put('api.example.', 'A', ['93.184.216.34'], ttl=60); put_negative('bad.example.', 'A', ttl=30)",
    "example_output": "hits before expiry, misses after TTL, negative hits return NXDOMAIN",
}


@dataclass(frozen=True)
class DnsCacheEntry:
    status: str  # "OK" | "NXDOMAIN"
    records: tuple[str, ...]
    expires_at: float


class DnsTtlCache:
    """In-memory DNS cache handling positive records and RFC 2308 negative TTLs."""

    def __init__(self, *, max_ttl: float = 3600.0, negative_ttl: float = 60.0) -> None:
        self.max_ttl = float(max_ttl)
        self.negative_ttl = float(negative_ttl)
        self._store: dict[tuple[str, str], DnsCacheEntry] = {}
        self.hits = 0
        self.negative_hits = 0
        self.misses = 0

    @staticmethod
    def _key(name: str, qtype: str) -> tuple[str, str]:
        return (name.strip().rstrip(".").lower(), qtype.strip().upper())

    def put_positive(
        self, name: str, qtype: str, records: list[str], *, ttl: float, now: float
    ) -> None:
        bounded = max(0.0, min(float(ttl), self.max_ttl))
        self._store[self._key(name, qtype)] = DnsCacheEntry(
            status="OK", records=tuple(records), expires_at=now + bounded
        )

    def put_negative(self, name: str, qtype: str, *, ttl: float, now: float) -> None:
        bounded = max(0.0, min(float(ttl), self.negative_ttl))
        self._store[self._key(name, qtype)] = DnsCacheEntry(
            status="NXDOMAIN", records=(), expires_at=now + bounded
        )

    def lookup(self, name: str, qtype: str, *, now: float) -> tuple[str, tuple[str, ...]]:
        key = self._key(name, qtype)
        entry = self._store.get(key)
        if entry is None or now >= entry.expires_at:
            if entry is not None:
                del self._store[key]
            self.misses += 1
            return ("MISS", ())
        if entry.status == "NXDOMAIN":
            self.negative_hits += 1
        else:
            self.hits += 1
        return (entry.status, entry.records)


def run_experiment() -> dict[str, Any]:
    cache = DnsTtlCache(max_ttl=120.0, negative_ttl=20.0)
    cache.put_positive("API.Example.com.", "a", ["93.184.216.34"], ttl=300.0, now=0.0)
    cache.put_negative("nope.example.com", "A", ttl=90.0, now=0.0)
    hit_50 = cache.lookup("api.example.com", "A", now=50.0)
    neg_15 = cache.lookup("nope.example.com", "A", now=15.0)
    neg_25 = cache.lookup("nope.example.com", "A", now=25.0)
    miss_130 = cache.lookup("api.example.com", "A", now=130.0)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"max_ttl": 120.0, "negative_ttl": 20.0},
        metrics={
            "positive_hit_at_50": hit_50[0],
            "negative_hit_at_15": neg_15[0],
            "negative_expired_at_25": neg_25[0],
            "positive_expired_at_130": miss_130[0],
            "stats": {
                "hits": cache.hits,
                "negative_hits": cache.negative_hits,
                "misses": cache.misses,
            },
        },
        observations=[
            "Positive TTL=300 was clamped to max_ttl=120 and expired cleanly at t=130.",
            "Negative NXDOMAIN TTL=90 was clamped to negative_ttl=20 and missed at t=25.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
