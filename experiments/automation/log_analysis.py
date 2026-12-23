"""Structured log analysis: regex parsing, p50/p95 latency percentiles, and error clustering."""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-004",
    "title": "Structured Log Analyzer",
    "category": "automation",
    "problem_statement": (
        "Extract operational health indicators—error rates, p50/p95 latency percentiles, "
        "and recurring failure signatures—from semi-structured key=value application logs."
    ),
    "explanation": (
        "Compiled regex extracts ISO timestamp, severity level, and trailing key=value "
        "fields in a single line-by-line pass. Nearest-rank percentile computation surfaces "
        "tail latency spikes that averages conceal."
    ),
    "time_complexity": "O(L log L) worst case due to latency sorting for exact percentiles",
    "space_complexity": "O(L) for latency arrays",
    "applications": [
        "Automated post-deploy regression triage",
        "Incident root-cause clustering by msg/status",
        "CLI health summaries for CI job logs",
    ],
    "limitations": [
        "Multiline stack traces require pre-joining before single-line regex matching.",
        "Exact percentile sorting scales with memory; huge logs should use t-digest/HDR histograms.",
    ],
    "example_input": "data/fixtures/application.log (12 structured log entries)",
    "example_output": "level counts, error_rate_pct, p95_latency_ms, top error signatures",
}

DEFAULT_FIXTURE = Path(__file__).resolve().parents[2] / "data" / "fixtures" / "application.log"
_LINE_RE = re.compile(r"^(?P<ts>\S+)\s+(?P<level>DEBUG|INFO|WARN|ERROR)\s+(?P<kv>.+)$")
_KV_RE = re.compile(r"([a-zA-Z_]+)=([^\s]+)")


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, math.ceil((pct / 100.0) * len(ordered)) - 1))
    return round(ordered[idx], 2)


def analyze_log_lines(lines: list[str]) -> dict[str, Any]:
    levels: Counter[str] = Counter()
    errors_by_msg: Counter[str] = Counter()
    latencies_by_service: dict[str, list[float]] = defaultdict(list)
    all_latencies: list[float] = []
    unparsed = 0

    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        match = _LINE_RE.match(line)
        if not match:
            unparsed += 1
            continue
        level = match.group("level")
        fields = dict(_KV_RE.findall(match.group("kv")))
        levels[level] += 1
        if "latency_ms" in fields:
            lat = float(fields["latency_ms"])
            all_latencies.append(lat)
            svc = fields.get("service", "unknown")
            latencies_by_service[svc].append(lat)
        if level == "ERROR":
            sig = f"{fields.get('service', 'unknown')}:{fields.get('msg', fields.get('status', 'error'))}"
            errors_by_msg[sig] += 1

    total = sum(levels.values())
    return {
        "total_parsed": total,
        "unparsed_lines": unparsed,
        "level_counts": dict(levels),
        "error_rate_pct": round((levels["ERROR"] / total) * 100.0, 1) if total else 0.0,
        "p50_latency_ms": percentile(all_latencies, 50),
        "p95_latency_ms": percentile(all_latencies, 95),
        "top_error_signatures": dict(errors_by_msg.most_common(5)),
        "service_p95_ms": {svc: percentile(vals, 95) for svc, vals in sorted(latencies_by_service.items())},
    }


def run_experiment() -> dict:
    lines = DEFAULT_FIXTURE.read_text(encoding="utf-8").splitlines()
    report = analyze_log_lines(lines)
    return build_result(
        task_id="AU-004",
        title=EXPERIMENT_META["title"],
        parameters={"fixture": DEFAULT_FIXTURE.name, "lines_read": len(lines)},
        metrics=report,
        observations=[
            f"Tail p95 latency ({report['p95_latency_ms']} ms) far exceeded median p50 ({report['p50_latency_ms']} ms) due to 5xx timeouts.",
            f"Clustered {report['level_counts'].get('ERROR', 0)} ERROR records into {len(report['top_error_signatures'])} unique signatures.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
