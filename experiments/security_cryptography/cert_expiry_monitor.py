"""Offline X.509-style certificate expiry window scanner."""

from __future__ import annotations

from datetime import UTC, datetime

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-028",
    "title": "Certificate Expiry Window Monitor",
    "category": "security_cryptography",
    "problem_statement": (
        "Audit TLS certificate metadata inventories against a reference timestamp to flag "
        "expired, critical (<14d), warning (<30d), and healthy certificates."
    ),
    "explanation": (
        "Parses ISO-8601 not_after timestamps deterministically without requiring network "
        "handshakes, computing exact remaining days and prioritizing renewal actions."
    ),
    "time_complexity": "O(N log N) sorting by days remaining",
    "space_complexity": "O(N) classification report",
    "applications": [
        "Automated TLS renewal alerting pipelines",
        "Ingress and service-mesh inventory audits",
        "Pre-deploy certificate hygiene checks",
    ],
    "limitations": [
        "Evaluates supplied metadata snapshots rather than opening live TLS sockets.",
        "Does not inspect revocation lists (CRL/OCSP) or chain signatures.",
    ],
    "example_input": "4 service certificates evaluated against 2026-12-23T00:00:00Z",
    "example_output": "1 expired, 1 critical, 1 warning, 1 healthy",
}


def classify_certificates(
    certs: list[dict[str, str]],
    *,
    now_iso: str,
    critical_days: int = 14,
    warning_days: int = 30,
) -> list[dict[str, object]]:
    now_dt = datetime.fromisoformat(now_iso.replace("Z", "+00:00")).astimezone(UTC)
    report: list[dict[str, object]] = []
    for cert in certs:
        exp_dt = datetime.fromisoformat(cert["not_after"].replace("Z", "+00:00")).astimezone(UTC)
        days_left = round((exp_dt - now_dt).total_seconds() / 86400.0, 2)
        if days_left <= 0:
            severity = "expired"
        elif days_left <= critical_days:
            severity = "critical"
        elif days_left <= warning_days:
            severity = "warning"
        else:
            severity = "healthy"
        report.append(
            {
                "domain": cert["domain"],
                "days_remaining": days_left,
                "severity": severity,
            }
        )
    report.sort(key=lambda item: float(item["days_remaining"]))  # type: ignore[arg-type]
    return report


def run_experiment() -> dict:
    inventory = [
        {"domain": "api.lab.internal", "not_after": "2026-12-20T00:00:00Z"},
        {"domain": "auth.lab.internal", "not_after": "2027-01-02T00:00:00Z"},
        {"domain": "edge.lab.internal", "not_after": "2027-01-15T00:00:00Z"},
        {"domain": "docs.lab.internal", "not_after": "2027-05-01T00:00:00Z"},
    ]
    results = classify_certificates(inventory, now_iso="2026-12-23T00:00:00Z")
    counts: dict[str, int] = {}
    for item in results:
        sev = str(item["severity"])
        counts[sev] = counts.get(sev, 0) + 1

    return build_result(
        task_id="SC-028",
        title=str(EXPERIMENT_META["title"]),
        parameters={"certificates": len(inventory), "critical_days": 14, "warning_days": 30},
        metrics={
            "severity_counts": counts,
            "most_urgent_domain": results[0]["domain"],
            "most_urgent_days": results[0]["days_remaining"],
        },
        observations=[
            "Sorted inventory placed expired and imminent renewals first for triage.",
            "Classified all 4 certificates into distinct expired, critical, warning, and healthy tiers.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
