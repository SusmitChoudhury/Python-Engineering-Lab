"""Severity-based alert routing with time-window fingerprint deduplication."""

from __future__ import annotations

from dataclasses import dataclass

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-023",
    "title": "Alert Router and Deduplicator",
    "category": "automation",
    "problem_statement": (
        "Prevent alert storms by routing operational events to severity-appropriate "
        "channels while suppressing duplicate fingerprints within a cooldown window."
    ),
    "explanation": (
        "Each Alert produces a deterministic (service, code, severity) fingerprint. "
        "If the same fingerprint was dispatched within dedup_window seconds, the router "
        "suppresses it; otherwise it dispatches to channels defined by severity policy."
    ),
    "time_complexity": "O(1) fingerprint lookup and routing per alert",
    "space_complexity": "O(U) for U distinct active fingerprints",
    "applications": [
        "On-call paging triage (critical -> pager, warn -> chat, info -> log)",
        "CI failure notification throttling",
        "Monitoring webhook relay deduplication",
    ],
    "limitations": [
        "In-memory suppression map resets on process restart.",
        "Does not batch/digest suppressed counts into summary reminders.",
    ],
    "example_input": "two identical critical billing timeouts within 60s, then info notice",
    "example_output": "first routed to ['pager', 'slack'], duplicate suppressed, info -> ['log']",
}

DEFAULT_ROUTES: dict[str, tuple[str, ...]] = {
    "info": ("log",),
    "warn": ("log", "slack"),
    "critical": ("log", "slack", "pager"),
}


@dataclass(frozen=True, slots=True)
class Alert:
    service: str
    code: str
    severity: str
    message: str
    timestamp: float

    @property
    def fingerprint(self) -> tuple[str, str, str]:
        return (self.service, self.code, self.severity)


class AlertRouter:
    """Routes alerts by severity while suppressing duplicates inside a cooldown window."""

    def __init__(
        self,
        *,
        routes: dict[str, tuple[str, ...]] | None = None,
        dedup_window: float = 300.0,
    ) -> None:
        self.routes = routes or DEFAULT_ROUTES
        self.dedup_window = dedup_window
        self._last_sent: dict[tuple[str, str, str], float] = {}
        self.suppressed_count = 0

    def route(self, alert: Alert) -> tuple[str, ...]:
        if alert.severity not in self.routes:
            raise ValueError(f"unknown severity: {alert.severity}")
        fp = alert.fingerprint
        last_ts = self._last_sent.get(fp)
        if last_ts is not None and (alert.timestamp - last_ts) < self.dedup_window:
            self.suppressed_count += 1
            return ()
        self._last_sent[fp] = alert.timestamp
        return self.routes[alert.severity]


def run_experiment() -> dict:
    router = AlertRouter(dedup_window=120.0)
    alerts = [
        Alert("billing", "timeout", "critical", "db timeout", 0.0),
        Alert("billing", "timeout", "critical", "db timeout", 30.0),
        Alert("api", "latency", "warn", "p95 elevated", 45.0),
        Alert("billing", "timeout", "critical", "db timeout", 130.0),
        Alert("sync", "done", "info", "sync ok", 140.0),
    ]
    dispatched = [
        {"service": a.service, "t": a.timestamp, "channels": list(router.route(a))}
        for a in alerts
    ]
    return build_result(
        task_id="AU-023",
        title=str(EXPERIMENT_META["title"]),
        parameters={"alert_count": len(alerts), "dedup_window_s": 120.0},
        metrics={
            "dispatched": dispatched,
            "suppressed_count": router.suppressed_count,
            "delivered_count": len(alerts) - router.suppressed_count,
        },
        observations=[
            "Suppressed the duplicate critical alert at t=30s inside the 120s cooldown window.",
            "Re-dispatched the same fingerprint at t=130s once the suppression window expired.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
