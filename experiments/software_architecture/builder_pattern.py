"""Fluent Builder pattern producing validated immutable ServiceConfig objects."""

from __future__ import annotations

from dataclasses import dataclass

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-003",
    "title": "Fluent Validated ConfigBuilder",
    "category": "software_architecture",
    "problem_statement": (
        "Construct complex immutable configuration objects with sensible defaults, "
        "chainable setters, and cross-field invariant validation before exposure."
    ),
    "explanation": (
        "ConfigBuilder accumulates optional settings via fluent methods returning self "
        "and freezes a ServiceConfig dataclass inside build(), raising ValueError if "
        "constraints such as port bounds, positive timeouts, or TLS requirements fail."
    ),
    "time_complexity": "O(1) per setter and O(t) validation for t tags",
    "space_complexity": "O(t) for configuration tags tuple",
    "applications": [
        "HTTP client, database pool, and RPC channel configuration builders",
        "SQL/query AST builders validating clauses before execution",
        "Readable test-object builders overriding only relevant fields",
    ],
    "limitations": [
        "Adds boilerplate compared with simple dataclasses when few invariants exist.",
        "Mutable builder instances must not be shared concurrently across threads.",
    ],
    "example_input": "ConfigBuilder('api').host('svc.local').port(8443).tls(True).build()",
    "example_output": "ServiceConfig(name='api', port=8443, tls=True, ...)",
}


@dataclass(frozen=True, slots=True)
class ServiceConfig:
    name: str
    host: str
    port: int
    timeout_s: float
    retries: int
    tls: bool
    tags: tuple[str, ...]


class ConfigBuilder:
    """Fluent builder enforcing invariants before returning immutable ServiceConfig."""

    def __init__(self, name: str) -> None:
        self._name = name
        self._host = "localhost"
        self._port = 8080
        self._timeout_s = 5.0
        self._retries = 3
        self._tls = False
        self._tags: list[str] = []

    def host(self, value: str) -> ConfigBuilder:
        self._host = value
        return self

    def port(self, value: int) -> ConfigBuilder:
        self._port = value
        return self

    def timeout(self, seconds: float) -> ConfigBuilder:
        self._timeout_s = seconds
        return self

    def retries(self, count: int) -> ConfigBuilder:
        self._retries = count
        return self

    def tls(self, enabled: bool) -> ConfigBuilder:
        self._tls = enabled
        return self

    def add_tag(self, tag: str) -> ConfigBuilder:
        self._tags.append(tag)
        return self

    def build(self) -> ServiceConfig:
        if not self._name.strip():
            raise ValueError("service name must be non-empty")
        if not (1 <= self._port <= 65535):
            raise ValueError(f"port out of range: {self._port}")
        if self._timeout_s <= 0.0:
            raise ValueError("timeout must be positive")
        if self._retries < 0:
            raise ValueError("retries cannot be negative")
        if self._tls and self._port == 80:
            raise ValueError("TLS cannot be enabled on plaintext port 80")
        return ServiceConfig(
            name=self._name,
            host=self._host,
            port=self._port,
            timeout_s=self._timeout_s,
            retries=self._retries,
            tls=self._tls,
            tags=tuple(sorted(set(self._tags))),
        )


def run_experiment() -> dict:
    cfg = (
        ConfigBuilder("payments-api")
        .host("payments.internal")
        .port(8443)
        .timeout(2.5)
        .retries(2)
        .tls(True)
        .add_tag("prod")
        .add_tag("pci")
        .add_tag("prod")
        .build()
    )
    rejected = False
    try:
        ConfigBuilder("bad").port(80).tls(True).build()
    except ValueError:
        rejected = True

    return build_result(
        task_id="SA-003",
        title=EXPERIMENT_META["title"],
        parameters={"service": cfg.name, "port": cfg.port, "tls": cfg.tls},
        metrics={
            "deduplicated_tags": list(cfg.tags),
            "invalid_config_rejected": rejected,
            "timeout_s": cfg.timeout_s,
        },
        observations=[
            "Builder deferred cross-field validation (TLS vs port 80) until build().",
            "Returned frozen dataclass with deduplicated sorted tags tuple.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
