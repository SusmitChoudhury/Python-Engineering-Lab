"""Repeatable benchmarking engine with wall-clock timing, memory tracking, and charts."""

from __future__ import annotations

import gc
import math
import platform
import statistics
import time
import tracemalloc
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from lab.config import (
    BENCHMARK_REPORTS_DIR,
    WEB_PUBLIC_CHARTS_DIR,
    atomic_write_json,
    atomic_write_text,
)

# Editorial palette matching web dashboard
PALETTE: dict[str, str] = {
    "ivory": "#FAF8F4",
    "panel": "#F3F0E8",
    "grid": "#DDD9CF",
    "charcoal": "#1E201D",
    "graphite": "#4A4D48",
}
SERIES_COLORS: tuple[str, ...] = (
    "#2E4A39",
    "#697349",
    "#A15B3E",
    "#4A4D48",
    "#8B816F",
    "#3B5E59",
)


def capture_environment() -> dict[str, Any]:
    """Capture deterministic execution environment metadata."""
    return {
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor() or "unknown",
        "cpu_count": _cpu_count(),
        "numpy_version": np.__version__,
        "pandas_version": pd.__version__,
        "captured_at": datetime.now(UTC).isoformat(),
    }


def _cpu_count() -> int:
    import os

    return os.cpu_count() or 1


def measure_callable(
    name: str,
    fn: Callable[[], Any],
    *,
    input_size: int,
    iterations: int = 7,
    warmup: int = 1,
    notes: str = "",
) -> dict[str, Any]:
    """Measure execution time and peak Python heap allocation for a callable."""
    for _ in range(max(0, warmup)):
        fn()

    samples_ms: list[float] = []
    last_result: Any = None
    gc.collect()

    for _ in range(max(1, iterations)):
        start = time.perf_counter_ns()
        last_result = fn()
        elapsed_ns = time.perf_counter_ns() - start
        samples_ms.append(elapsed_ns / 1_000_000.0)

    # Measure peak memory in an isolated single run
    gc.collect()
    tracemalloc.start()
    try:
        fn()
        _, peak_bytes = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    mean_ms = statistics.fmean(samples_ms)
    median_ms = statistics.median(samples_ms)
    stdev_ms = statistics.stdev(samples_ms) if len(samples_ms) > 1 else 0.0
    sorted_samples = sorted(samples_ms)
    p95_idx = min(len(sorted_samples) - 1, max(0, math.ceil(0.95 * len(sorted_samples)) - 1))
    throughput = (input_size / (mean_ms / 1000.0)) if mean_ms > 0 and input_size > 0 else 0.0

    return {
        "implementation": name,
        "input_size": input_size,
        "iterations": iterations,
        "warmup": warmup,
        "min_ms": round(min(samples_ms), 4),
        "median_ms": round(median_ms, 4),
        "mean_ms": round(mean_ms, 4),
        "max_ms": round(max(samples_ms), 4),
        "p95_ms": round(sorted_samples[p95_idx], 4),
        "stdev_ms": round(stdev_ms, 4),
        "peak_memory_kb": round(peak_bytes / 1024.0, 2),
        "throughput_ops_sec": round(throughput, 1),
        "notes": notes,
        "result_checksum": _checksum(last_result),
    }


def _checksum(value: Any) -> str:
    """Short non-invasive sanity summary so benchmark outputs aren't trivially dead code."""
    if value is None:
        return "none"
    if isinstance(value, (int, float, bool)):
        return f"{type(value).__name__}:{value}"
    if hasattr(value, "__len__"):
        try:
            return f"{type(value).__name__}(len={len(value)})"
        except TypeError:
            pass
    return type(value).__name__


def annotate_relative_speedups(measurements: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Attach relative speedup vs slowest implementation inside each input_size group."""
    groups: dict[int, list[dict[str, Any]]] = {}
    for row in measurements:
        groups.setdefault(int(row["input_size"]), []).append(row)

    annotated: list[dict[str, Any]] = []
    for size in sorted(groups):
        group = groups[size]
        max_mean = max(float(item["mean_ms"]) for item in group) or 1.0
        min_mean = min(float(item["mean_ms"]) for item in group)
        for item in group:
            mean_val = float(item["mean_ms"])
            speedup = (max_mean / mean_val) if mean_val > 0 else 0.0
            ratio_to_fastest = (mean_val / min_mean) if min_mean > 0 else 1.0
            enriched = dict(item)
            enriched["speedup_vs_slowest"] = round(speedup, 2)
            enriched["ratio_to_fastest"] = round(ratio_to_fastest, 2)
            annotated.append(enriched)
    return annotated


def render_benchmark_chart(
    suite: dict[str, Any],
    output_path: Path,
    mirror_dir: Path | None = WEB_PUBLIC_CHARTS_DIR,
) -> Path:
    """Render a clean editorial Matplotlib chart comparing measured execution times."""
    measurements = suite["measurements"]
    sizes = sorted({int(m["input_size"]) for m in measurements})
    implementations = list(dict.fromkeys(str(m["implementation"]) for m in measurements))

    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.4), dpi=150)
    fig.patch.set_facecolor(PALETTE["ivory"])

    # Left panel: Mean execution time
    ax1 = axes[0]
    ax1.set_facecolor(PALETTE["panel"])
    if len(sizes) > 1:
        for idx, impl in enumerate(implementations):
            pts = sorted(
                (int(m["input_size"]), float(m["mean_ms"]))
                for m in measurements
                if m["implementation"] == impl
            )
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            ax1.plot(
                xs,
                ys,
                marker="o",
                linewidth=2.0,
                markersize=5,
                color=SERIES_COLORS[idx % len(SERIES_COLORS)],
                label=impl,
            )
        ax1.set_xlabel("Input size (n)", fontsize=9, color=PALETTE["graphite"])
    else:
        means = [
            next(float(m["mean_ms"]) for m in measurements if m["implementation"] == impl)
            for impl in implementations
        ]
        colors = [SERIES_COLORS[i % len(SERIES_COLORS)] for i in range(len(implementations))]
        bars = ax1.bar(range(len(implementations)), means, color=colors, width=0.58)
        ax1.set_xticks(range(len(implementations)))
        ax1.set_xticklabels(implementations, rotation=18, ha="right", fontsize=8.5, color=PALETTE["charcoal"])
        for bar, val in zip(bars, means, strict=False):
            ax1.text(
                bar.get_x() + bar.get_width() / 2,
                val,
                f"{val:.2f} ms",
                ha="center",
                va="bottom",
                fontsize=7.5,
                color=PALETTE["charcoal"],
            )
        ax1.set_ylim(0, max(means) * 1.18 if means else 1.0)

    ax1.set_title("Mean Execution Time (ms, lower is faster)", fontsize=10, color=PALETTE["charcoal"], pad=10, fontweight="bold")
    ax1.set_ylabel("Time (ms)", fontsize=9, color=PALETTE["graphite"])
    ax1.grid(True, axis="y", color=PALETTE["grid"], linestyle="-", linewidth=0.7)
    ax1.set_axisbelow(True)
    for spine in ("top", "right"):
        ax1.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax1.spines[spine].set_color("#C9C4B8")
    ax1.tick_params(colors=PALETTE["graphite"], labelsize=8.5)
    if len(sizes) > 1:
        ax1.legend(frameon=False, fontsize=8, loc="upper left")

    # Right panel: Peak memory at largest input size
    ax2 = axes[1]
    ax2.set_facecolor(PALETTE["panel"])
    largest_size = max(sizes)
    largest_rows = [m for m in measurements if int(m["input_size"]) == largest_size]
    labels = [str(m["implementation"]) for m in largest_rows]
    memories = [float(m["peak_memory_kb"]) for m in largest_rows]
    colors = [SERIES_COLORS[i % len(SERIES_COLORS)] for i in range(len(labels))]
    y_pos = range(len(labels))
    bars = ax2.barh(y_pos, memories, color=colors, height=0.56)
    ax2.set_yticks(list(y_pos))
    ax2.set_yticklabels(labels, fontsize=8.5, color=PALETTE["charcoal"])
    ax2.invert_yaxis()
    ax2.set_title(f"Peak Traced Memory (KB at n={largest_size:,})", fontsize=10, color=PALETTE["charcoal"], pad=10, fontweight="bold")
    ax2.set_xlabel("Peak Memory (KB)", fontsize=9, color=PALETTE["graphite"])
    ax2.grid(True, axis="x", color=PALETTE["grid"], linestyle="-", linewidth=0.7)
    ax2.set_axisbelow(True)
    for spine in ("top", "right"):
        ax2.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax2.spines[spine].set_color("#C9C4B8")
    ax2.tick_params(colors=PALETTE["graphite"], labelsize=8.5)
    max_mem = max(memories) if memories else 1.0
    ax2.set_xlim(0, max_mem * 1.26)
    for bar, mem in zip(bars, memories, strict=False):
        ax2.text(
            mem + max_mem * 0.02,
            bar.get_y() + bar.get_height() / 2,
            f"{mem:.1f} KB",
            va="center",
            fontsize=7.5,
            color=PALETTE["charcoal"],
        )

    fig.suptitle(
        f"{suite['title']}  |  Python {suite['environment']['python_version']}",
        fontsize=11.5,
        fontweight="bold",
        color=PALETTE["charcoal"],
        y=0.99,
    )
    plt.tight_layout(rect=(0, 0, 1, 0.94))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, facecolor=PALETTE["ivory"])
    if mirror_dir is not None:
        mirror_dir.mkdir(parents=True, exist_ok=True)
        fig.savefig(mirror_dir / output_path.name, facecolor=PALETTE["ivory"])
    plt.close(fig)
    return output_path


def render_benchmark_markdown(suite: dict[str, Any]) -> str:
    """Render detailed Markdown documentation for a completed benchmark suite."""
    env = suite["environment"]
    lines = [
        f"# Benchmark Report: {suite['title']}",
        "",
        f"- **Benchmark ID:** `{suite['id']}`",
        f"- **Category:** `{suite['category']}`",
        f"- **Executed At (UTC):** `{suite['executed_at']}`",
        f"- **Environment:** Python `{env['python_version']}` · NumPy `{env['numpy_version']}` · Pandas `{env['pandas_version']}` · {env['platform']} ({env['cpu_count']} CPUs)",
        "",
        "## Objective",
        "",
        suite["description"],
        "",
        "## Measurements",
        "",
        "| Implementation | Input Size | Iterations | Mean (ms) | Median (ms) | P95 (ms) | Std Dev (ms) | Peak Mem (KB) | Speedup vs Slowest |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for m in suite["measurements"]:
        lines.append(
            f"| {m['implementation']} | {int(m['input_size']):,} | {m['iterations']} | "
            f"{m['mean_ms']:.4f} | {m['median_ms']:.4f} | {m['p95_ms']:.4f} | {m['stdev_ms']:.4f} | "
            f"{m['peak_memory_kb']:.2f} | {m['speedup_vs_slowest']:.2f}x |"
        )
    lines.extend(["", "## Technical Observations", ""])
    for obs in suite.get("observations", []):
        lines.append(f"- {obs}")
    if suite.get("chart_filename"):
        lines.extend(["", "## Visual Comparison", "", f"![{suite['title']}]({suite['chart_filename']})", ""])
    lines.extend(
        [
            "## Methodology Notes",
            "",
            "- Measured using `time.perf_counter_ns()` after explicit warmup iterations and garbage collection.",
            "- Peak Python heap allocation captured with `tracemalloc` in an isolated run (excludes C-level buffers outside Python allocator).",
            "- All numbers represent real executions in the recorded environment above; no synthetic estimates are used.",
            "",
        ]
    )
    return "\n".join(lines)


def save_benchmark_suite(
    suite: dict[str, Any],
    output_dir: Path = BENCHMARK_REPORTS_DIR,
    mirror_charts: bool = True,
) -> dict[str, str]:
    """Persist benchmark JSON, Markdown report, and Matplotlib chart."""
    output_dir.mkdir(parents=True, exist_ok=True)
    bench_id = str(suite["id"])
    chart_name = f"{bench_id}.png"
    chart_path = output_dir / chart_name

    enriched = dict(suite)
    enriched["measurements"] = annotate_relative_speedups(list(suite["measurements"]))
    enriched["chart_filename"] = chart_name
    enriched["chart_web_path"] = f"/charts/{chart_name}"

    render_benchmark_chart(
        enriched,
        chart_path,
        mirror_dir=WEB_PUBLIC_CHARTS_DIR if mirror_charts else None,
    )

    json_path = output_dir / f"{bench_id}.json"
    md_path = output_dir / f"{bench_id}.md"
    atomic_write_json(json_path, enriched)
    atomic_write_text(md_path, render_benchmark_markdown(enriched))

    return {
        "json": str(json_path),
        "markdown": str(md_path),
        "chart": str(chart_path),
    }


def run_benchmark_by_id(
    benchmark_id: str,
    output_dir: Path = BENCHMARK_REPORTS_DIR,
    mirror_charts: bool = True,
) -> dict[str, Any]:
    """Look up and execute a registered real benchmark suite."""
    from benchmarks.runner import BENCHMARK_SUITES

    if benchmark_id not in BENCHMARK_SUITES:
        available = ", ".join(sorted(BENCHMARK_SUITES))
        raise KeyError(f"Unknown benchmark_id {benchmark_id!r}. Available: {available}")

    suite_fn = BENCHMARK_SUITES[benchmark_id]
    raw_suite = suite_fn()
    raw_suite.setdefault("id", benchmark_id)
    raw_suite.setdefault("executed_at", datetime.now(UTC).isoformat())
    raw_suite.setdefault("environment", capture_environment())
    raw_suite["measurements"] = annotate_relative_speedups(raw_suite["measurements"])
    paths = save_benchmark_suite(raw_suite, output_dir=output_dir, mirror_charts=mirror_charts)
    raw_suite["report_paths"] = paths
    return raw_suite
