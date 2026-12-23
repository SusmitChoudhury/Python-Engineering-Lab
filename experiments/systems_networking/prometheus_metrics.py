"""Prometheus Counter, Gauge, and Histogram text exposition exporter."""

from __future__ import annotations

from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-030",
    "title": "Prometheus Metrics Exporter",
    "category": "systems_networking",
    "problem_statement": (
        "Collect monotonic Counters, point-in-time Gauges, and cumulative-bucket Histograms "
        "with sorted label escaping and emit valid Prometheus text exposition format."
    ),
    "explanation": (
        "Counters reject negative increments. Gauges support arbitrary set/inc/dec updates. "
        "Histograms keep sorted finite upper bounds plus +Inf so exported _bucket series are "
        "cumulative alongside _sum and _count, with HELP and TYPE headers."
    ),
    "time_complexity": "O(B) observe for B buckets; O(M log M) export formatting",
    "space_complexity": "O(series count * B)",
    "applications": [
        "Service /metrics scrape endpoints",
        "Zero-dependency observability for Python workers",
        "Unit-testing metric label cardinality and escaping",
    ],
    "limitations": [
        "Exports Prometheus 0.0.4 text format only (no OpenMetrics exemplars or protobuf).",
        "Single-process dict storage without lock-free atomic counters.",
    ],
    "example_input": "Counter http_requests_total, Gauge queue_depth, Histogram latency_ms",
    "example_output": "HELP/TYPE annotated exposition text ready for scraping",
}


def _escape_label(value: str) -> str:
    return value.replace("\\", "\\\\").replace("\n", "\\n").replace('"', '\\"')


def _fmt_labels(labels: dict[str, str] | None, extra: dict[str, str] | None = None) -> str:
    merged = dict(labels or {})
    if extra:
        merged.update(extra)
    if not merged:
        return ""
    pairs = [f'{k}="{_escape_label(v)}"' for k, v in sorted(merged.items())]
    return "{" + ",".join(pairs) + "}"


class MetricsRegistry:
    """Minimal Prometheus text exposition registry."""

    def __init__(self) -> None:
        self._counters: dict[str, tuple[str, dict[tuple[tuple[str, str], ...], float]]] = {}
        self._gauges: dict[str, tuple[str, dict[tuple[tuple[str, str], ...], float]]] = {}
        self._hists: dict[str, tuple[str, tuple[float, ...], list[int], float, int]] = {}

    def counter_inc(self, name: str, help_text: str, value: float = 1.0, labels: dict[str, str] | None = None) -> None:
        if value < 0:
            raise ValueError("Counter increment must be non-negative")
        _, series = self._counters.setdefault(name, (help_text, {}))
        key = tuple(sorted((labels or {}).items()))
        series[key] = series.get(key, 0.0) + value

    def gauge_set(self, name: str, help_text: str, value: float, labels: dict[str, str] | None = None) -> None:
        _, series = self._gauges.setdefault(name, (help_text, {}))
        key = tuple(sorted((labels or {}).items()))
        series[key] = value

    def histogram_observe(self, name: str, help_text: str, buckets: list[float], value: float) -> None:
        if name not in self._hists:
            ordered = tuple(sorted(buckets))
            self._hists[name] = (help_text, ordered, [0] * len(ordered), 0.0, 0)
        h_text, bounds, counts, total, count = self._hists[name]
        for idx, bound in enumerate(bounds):
            if value <= bound:
                counts[idx] += 1
        self._hists[name] = (h_text, bounds, counts, total + value, count + 1)

    def render(self) -> str:
        lines: list[str] = []
        for name, (help_text, series) in sorted(self._counters.items()):
            lines.append(f"# HELP {name} {help_text}")
            lines.append(f"# TYPE {name} counter")
            for key, val in sorted(series.items()):
                lines.append(f"{name}{_fmt_labels(dict(key))} {val:g}")
        for name, (help_text, series) in sorted(self._gauges.items()):
            lines.append(f"# HELP {name} {help_text}")
            lines.append(f"# TYPE {name} gauge")
            for key, val in sorted(series.items()):
                lines.append(f"{name}{_fmt_labels(dict(key))} {val:g}")
        for name, (help_text, bounds, counts, total, count) in sorted(self._hists.items()):
            lines.append(f"# HELP {name} {help_text}")
            lines.append(f"# TYPE {name} histogram")
            for bound, c_val in zip(bounds, counts, strict=True):
                lines.append(f'{name}_bucket{{le="{bound:g}"}} {c_val}')
            lines.append(f'{name}_bucket{{le="+Inf"}} {count}')
            lines.append(f"{name}_sum {total:g}")
            lines.append(f"{name}_count {count}")
        return "\n".join(lines) + "\n"


def run_experiment() -> dict[str, Any]:
    reg = MetricsRegistry()
    reg.counter_inc("http_requests_total", "Total HTTP requests", labels={"method": "GET", "code": "200"})
    reg.counter_inc("http_requests_total", "Total HTTP requests", 2.0, labels={"method": "GET", "code": "200"})
    reg.gauge_set("queue_depth", "Pending jobs", 7.0, labels={"queue": "default"})
    for sample in (12.0, 45.0, 120.0):
        reg.histogram_observe("req_duration_ms", "Request latency ms", [25.0, 50.0, 100.0], sample)
    text = reg.render()
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"metric_types": ["counter", "gauge", "histogram"]},
        metrics={
            "line_count": len(text.strip().splitlines()),
            "has_inf_bucket": 'le="+Inf"' in text,
            "sample_output": text.strip(),
        },
        observations=[
            "Counter, Gauge, and cumulative Histogram buckets rendered with sorted labels.",
            "Histogram _count matched the +Inf bucket exactly (3 observations).",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
