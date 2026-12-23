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

# Natural high-contrast palette matching dashboard and reports
PALETTE: dict[str, str] = {
    "ivory": "#FCFAF5",
    "panel": "#FFFFFF",
    "grid": "#E2E8F0",
    "charcoal": "#0F172A",
    "graphite": "#475569",
}
SERIES_COLORS: tuple[str, ...] = (
    "#15803D",  # Forest Emerald
    "#0284C7",  # Sky Blue
    "#D97706",  # Warm Amber
    "#DC2626",  # Crimson Red
    "#334155",  # Deep Slate
    "#0F766E",  # Ocean Teal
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


def _style_axis(ax: Any, grid_axis: str) -> None:
    ax.set_facecolor(PALETTE["panel"])
    ax.grid(True, axis=grid_axis, color=PALETTE["grid"], linestyle="-", linewidth=0.8)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color("#CBD5E1")
    ax.tick_params(colors=PALETTE["graphite"], labelsize=8.5)


def render_benchmark_chart(
    suite: dict[str, Any],
    output_path: Path,
    mirror_dir: Path | None = WEB_PUBLIC_CHARTS_DIR,
) -> Path:
    """Render an optimized, auto-scaled Matplotlib chart comparing speed and memory."""
    from matplotlib.ticker import FuncFormatter

    measurements = suite["measurements"]
    sizes = sorted({int(m["input_size"]) for m in measurements})
    implementations = list(dict.fromkeys(str(m["implementation"]) for m in measurements))
    color_for = {impl: SERIES_COLORS[i % len(SERIES_COLORS)] for i, impl in enumerate(implementations)}

    fig, axes = plt.subplots(1, 2, figsize=(12.4, 5.0), dpi=160)
    fig.patch.set_facecolor(PALETTE["ivory"])

    # Left panel: Mean execution time with automatic log scale when dynamic range > 20x
    ax1 = axes[0]
    _style_axis(ax1, "y" if len(sizes) > 1 else "x")
    pos_means = [float(m["mean_ms"]) for m in measurements if float(m["mean_ms"]) > 0]
    use_log = bool(pos_means) and (max(pos_means) / min(pos_means) > 20.0)

    if len(sizes) > 1:
        for impl in implementations:
            pts = sorted(
                (int(m["input_size"]), float(m["mean_ms"]))
                for m in measurements
                if m["implementation"] == impl
            )
            xs = [p[0] for p in pts]
            ys = [max(p[1], 1e-4) if use_log else p[1] for p in pts]
            ax1.plot(
                xs,
                ys,
                marker="o",
                linewidth=2.4,
                markersize=5.5,
                color=color_for[impl],
                label=impl,
            )
        if use_log:
            ax1.set_yscale("log")
            ax1.yaxis.set_major_formatter(FuncFormatter(lambda val, _: f"{val:g}"))
            pos_vals = [float(m["mean_ms"]) for m in measurements if float(m["mean_ms"]) > 0]
            if pos_vals:
                ax1.set_ylim(min(pos_vals) * 0.65, max(pos_vals) * 4.5)
        ax1.xaxis.set_major_formatter(FuncFormatter(lambda val, _: f"{int(val):,}"))
        ax1.set_xlabel("Input size (n)", fontsize=9.5, color=PALETTE["graphite"], fontweight="bold")
        ax1.set_ylabel("Time (ms)", fontsize=9.5, color=PALETTE["graphite"], fontweight="bold")
        ax1.legend(
            frameon=True,
            facecolor=PALETTE["panel"],
            edgecolor="#CBD5E1",
            fontsize=7.8,
            ncol=2 if len(implementations) > 2 else 1,
            loc="upper left",
        )
    else:
        single_rows = sorted(
            [m for m in measurements if m["implementation"] in color_for],
            key=lambda m: float(m["mean_ms"]),
        )
        labels = [str(m["implementation"]) for m in single_rows]
        means = [float(m["mean_ms"]) for m in single_rows]
        speedups = [float(m.get("speedup_vs_slowest", 1.0)) for m in single_rows]
        y_pos = list(range(len(labels)))
        bars = ax1.barh(y_pos, means, color=[color_for[lbl] for lbl in labels], height=0.56)
        ax1.set_yticks(y_pos)
        ax1.set_yticklabels(labels, fontsize=8.8, color=PALETTE["charcoal"], fontweight="bold")
        ax1.invert_yaxis()
        if use_log and means:
            ax1.set_xscale("log")
            ax1.xaxis.set_major_formatter(FuncFormatter(lambda val, _: f"{val:g}"))
            ax1.set_xlim(left=max(min(means) * 0.25, 1e-4), right=max(means) * 5.2)
        else:
            ax1.set_xlim(0, max(means) * 1.42 if means else 1.0)
        for bar, val, sp in zip(bars, means, speedups, strict=False):
            tag = f"{val:.3f} ms ({sp:.1f}x)" if sp > 1.05 else f"{val:.3f} ms"
            x_text = val * 1.14 if use_log else val + (max(means) * 0.025 if means else 0.02)
            ax1.text(
                x_text,
                bar.get_y() + bar.get_height() / 2,
                tag,
                va="center",
                fontsize=8.0,
                fontweight="bold",
                color=PALETTE["charcoal"],
            )
        ax1.set_xlabel("Mean Time (ms, shorter is faster)", fontsize=9.5, color=PALETTE["graphite"], fontweight="bold")

    scale_note = " · log scale" if use_log else ""
    ax1.set_title(
        f"Mean Execution Time (ms{scale_note})",
        fontsize=10.5,
        color=PALETTE["charcoal"],
        pad=10,
        fontweight="bold",
    )

    # Right panel: Peak memory at largest input size
    ax2 = axes[1]
    _style_axis(ax2, "x")
    largest_size = max(sizes)
    largest_rows = sorted(
        [m for m in measurements if int(m["input_size"]) == largest_size],
        key=lambda m: float(m["peak_memory_kb"]),
    )
    labels = [str(m["implementation"]) for m in largest_rows]
    memories = [float(m["peak_memory_kb"]) for m in largest_rows]
    colors = [color_for.get(lbl, SERIES_COLORS[i % len(SERIES_COLORS)]) for i, lbl in enumerate(labels)]
    y_pos = list(range(len(labels)))
    bars = ax2.barh(y_pos, memories, color=colors, height=0.56)
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(labels, fontsize=8.8, color=PALETTE["charcoal"], fontweight="bold")
    ax2.invert_yaxis()
    ax2.set_title(
        f"Peak Traced Memory (KB at n={largest_size:,})",
        fontsize=10.5,
        color=PALETTE["charcoal"],
        pad=10,
        fontweight="bold",
    )
    ax2.set_xlabel("Peak Heap Memory (KB, smaller is lighter)", fontsize=9.5, color=PALETTE["graphite"], fontweight="bold")
    max_mem = max(memories) if memories else 1.0
    ax2.set_xlim(0, max_mem * 1.32)
    for bar, mem in zip(bars, memories, strict=False):
        ax2.text(
            mem + max_mem * 0.025,
            bar.get_y() + bar.get_height() / 2,
            f"{mem:.1f} KB",
            va="center",
            fontsize=8.0,
            fontweight="bold",
            color=PALETTE["charcoal"],
        )

    fig.suptitle(
        f"{suite['title']}  ·  Python {suite['environment']['python_version']}",
        fontsize=12,
        fontweight="bold",
        color=PALETTE["charcoal"],
        y=0.985,
    )
    plt.tight_layout(rect=(0.01, 0.01, 0.99, 0.93), w_pad=3.0)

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
