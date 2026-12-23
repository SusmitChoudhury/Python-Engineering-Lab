"""Structured Markdown and JSON technical report generator with deduplication."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from lab.config import (
    DAILY_REPORTS_DIR,
    WEEKLY_REPORTS_DIR,
    atomic_write_json,
    atomic_write_text,
)
from lab.models import CATEGORY_LABELS, ExecutionRecord, TaskSpec


def _content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _write_if_changed(path: Path, content: str) -> bool:
    """Avoid rewriting identical reports (returns True if file was created or updated)."""
    if path.exists():
        existing = path.read_text(encoding="utf-8")
        if _content_hash(existing) == _content_hash(content):
            return False
    atomic_write_text(path, content)
    return True


def generate_daily_report(
    task: TaskSpec,
    record: ExecutionRecord,
    output_dir: Path = DAILY_REPORTS_DIR,
) -> tuple[Path, Path, bool]:
    """Generate structured Markdown + JSON report for a task execution."""
    output_dir.mkdir(parents=True, exist_ok=True)
    run_date = record.started_at[:10]
    slug = task.id.lower()
    md_path = output_dir / f"{run_date}_{slug}.md"
    json_path = output_dir / f"{run_date}_{slug}.json"

    category_label = CATEGORY_LABELS.get(task.category, task.category)
    env = record.environment
    exp_out = record.experiment_output or {}
    observations = exp_out.get("observations") or []
    limitations = exp_out.get("limitations") or [
        "Results reflect synthetic/deterministic benchmark inputs under a single execution environment."
    ]
    parameters = exp_out.get("parameters") or {}
    metrics = exp_out.get("metrics") or {}

    bench = record.benchmark_summary
    status_label = record.status.upper()

    lines = [
        f"# Daily Engineering Report: {task.title}",
        "",
        f"- **Task ID:** `{task.id}`",
        f"- **Category:** {category_label}",
        f"- **Execution Date (UTC):** `{record.started_at}`",
        f"- **Run ID:** `{record.run_id}`",
        f"- **Trigger:** `{record.trigger}`",
        f"- **Status:** **{status_label}**",
        f"- **Attempts:** {record.attempts}",
        f"- **Total Duration:** {record.duration_ms:.2f} ms",
        f"- **Environment:** Python `{env.get('python_version', 'unknown')}` on `{env.get('platform', 'unknown')}`",
        "",
        "## Objective",
        "",
        task.description,
        "",
        "## Methodology",
        "",
        f"1. Validated task registry entry and safe path bounds for `{task.execution_script}`.",
        f"2. Executed module script in an isolated subprocess (`shell=False`, timeout `{task.timeout_seconds}s`).",
        f"3. Verified expected JSON schema keys against actual stdout payload.",
        f"4. Executed verification test suite via `{task.test_command}`.",
    ]
    if task.benchmark_id:
        lines.append(
            f"5. Executed repeatable comparative benchmark suite `{task.benchmark_id}` and recorded timing/memory profiles."
        )

    lines.extend(["", "## Input Parameters", ""])
    if parameters:
        lines.append("```json")
        lines.append(json.dumps(parameters, indent=2))
        lines.append("```")
    else:
        lines.append("Default deterministic module parameters were used.")

    lines.extend(["", "## Actual Results", ""])
    if metrics:
        lines.append("| Metric | Measured Value |")
        lines.append("| --- | --- |")
        for key, value in metrics.items():
            lines.append(f"| {key} | `{value}` |")
    elif exp_out:
        lines.append("```json")
        lines.append(json.dumps(exp_out, indent=2))
        lines.append("```")
    else:
        lines.append("No structured experiment metrics emitted.")

    lines.extend(
        [
            "",
            "## Test Results",
            "",
            f"- **Command:** `{task.test_command}`",
            f"- **Passed:** {record.tests_passed}",
            f"- **Failed:** {record.tests_failed}",
            f"- **Skipped:** {record.tests_skipped}",
            f"- **Total Recorded:** {record.tests_total}",
            "",
        ]
    )

    if record.validation_errors:
        lines.extend(["### Validation Errors", ""])
        for err in record.validation_errors:
            lines.append(f"- {err}")
        lines.append("")

    if record.error_message:
        lines.extend(["### Failure Detail", "", f"```\n{record.error_message}\n```", ""])

    lines.extend(["## Benchmark Results", ""])
    if bench and bench.get("measurements"):
        lines.extend(
            [
                f"Benchmark suite: **`{bench.get('title', bench.get('id'))}`** (`reports/benchmarks/{bench.get('id')}.md`).",
                "",
                "| Implementation | Input Size | Mean (ms) | Median (ms) | Peak Mem (KB) | Speedup vs Slowest |",
                "| --- | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for m in bench["measurements"][:12]:
            lines.append(
                f"| {m['implementation']} | {int(m['input_size']):,} | {m['mean_ms']:.4f} | "
                f"{m['median_ms']:.4f} | {m['peak_memory_kb']:.2f} | {m['speedup_vs_slowest']:.2f}x |"
            )
    else:
        lines.append("No comparative benchmark suite attached to this task.")

    lines.extend(["", "## Execution Time", "", f"- **End-to-End Duration:** `{record.duration_ms:.2f} ms` ({record.duration_ms / 1000.0:.2f} s)", ""])

    lines.extend(["## Technical Observations", ""])
    if observations:
        for obs in observations:
            lines.append(f"- {obs}")
    else:
        lines.append(
            f"- Module exited with code `{record.exit_code}` and `{record.tests_passed}/{record.tests_total}` tests passing."
        )

    lines.extend(["", "## Limitations", ""])
    for lim in limitations:
        lines.append(f"- {lim}")

    lines.extend(["", "## Conclusion", ""])
    if record.status == "completed":
        lines.append(
            f"Task `{task.id}` ({task.title}) passed execution validation and all automated unit tests. "
            "Artifacts are ready for review via pull request."
        )
    else:
        lines.append(
            f"Task `{task.id}` ({task.title}) did **not** succeed (`{record.status}`). "
            "It has not been marked completed and requires investigation before merging."
        )
    lines.append("")

    markdown = "\n".join(lines)
    report_payload: dict[str, Any] = {
        "schema_version": 1,
        "report_type": "daily",
        "title": task.title,
        "task_id": task.id,
        "category": task.category,
        "category_label": category_label,
        "execution_date": record.started_at,
        "run_id": record.run_id,
        "status": record.status,
        "duration_ms": record.duration_ms,
        "tests": {
            "passed": record.tests_passed,
            "failed": record.tests_failed,
            "skipped": record.tests_skipped,
            "total": record.tests_total,
        },
        "parameters": parameters,
        "metrics": metrics,
        "observations": observations,
        "limitations": limitations,
        "benchmark_id": bench.get("id") if bench else None,
        "benchmark_measurements": bench.get("measurements", []) if bench else [],
        "environment": env,
        "error_message": record.error_message,
        "content_hash": _content_hash(markdown),
        "markdown_file": md_path.name,
    }

    md_changed = _write_if_changed(md_path, markdown)
    json_content = json.dumps(report_payload, indent=2, ensure_ascii=False) + "\n"
    json_changed = _write_if_changed(json_path, json_content)
    return md_path, json_path, (md_changed or json_changed)


def generate_weekly_report(
    records: list[dict[str, Any]],
    tasks: list[TaskSpec],
    reference_utc: datetime | None = None,
    output_dir: Path = WEEKLY_REPORTS_DIR,
) -> tuple[Path, Path, bool]:
    """Generate a consolidated weekly engineering summary report."""
    output_dir.mkdir(parents=True, exist_ok=True)
    ref = reference_utc or datetime.now(UTC)
    iso_year, iso_week, _ = ref.isocalendar()
    week_key = f"{iso_year}-W{iso_week:02d}"
    md_path = output_dir / f"{week_key}.md"
    json_path = output_dir / f"{week_key}.json"

    completed_runs = [r for r in records if r.get("status") == "completed"]
    failed_runs = [r for r in records if r.get("status") == "failed"]
    pending_tasks = [t for t in tasks if t.status == "pending"]
    completed_tasks = [t for t in tasks if t.status == "completed"]
    failed_tasks = [t for t in tasks if t.status == "failed"]

    total_passed = sum(int(r.get("tests_passed", 0)) for r in records)
    total_failed = sum(int(r.get("tests_failed", 0)) for r in records)
    total_duration_s = sum(float(r.get("duration_ms", 0.0)) for r in records) / 1000.0

    benchmarks_seen: list[dict[str, Any]] = []
    for r in completed_runs:
        bs = r.get("benchmark_summary")
        if bs and bs.get("id"):
            benchmarks_seen.append(
                {
                    "id": bs["id"],
                    "title": bs.get("title", bs["id"]),
                    "measurements_count": len(bs.get("measurements", [])),
                }
            )

    lines = [
        f"# Weekly Engineering Summary — {week_key}",
        "",
        f"- **Period Ending (UTC):** `{ref.isoformat()}`",
        f"- **Recorded Runs in Window:** {len(records)} ({len(completed_runs)} completed, {len(failed_runs)} failed)",
        f"- **Tests Executed:** {total_passed} passed, {total_failed} failed",
        f"- **Cumulative Execution Duration:** {total_duration_s:.2f} s",
        f"- **Library Registry Progress:** {len(completed_tasks)} / {len(tasks)} completed ({len(pending_tasks)} pending, {len(failed_tasks)} failed)",
        "",
        "## Completed Experiments",
        "",
    ]
    if completed_runs:
        lines.append("| Date | Task ID | Title | Category | Tests | Duration (ms) |")
        lines.append("| --- | --- | --- | --- | ---: | ---: |")
        for r in completed_runs:
            lines.append(
                f"| {str(r.get('started_at', ''))[:10]} | `{r.get('task_id')}` | {r.get('task_title')} | "
                f"{CATEGORY_LABELS.get(str(r.get('category')), str(r.get('category')))} | "
                f"{r.get('tests_passed', 0)}/{r.get('tests_total', 0)} | {float(r.get('duration_ms', 0)):.1f} |"
            )
    else:
        lines.append("No completed experiments were recorded during this window.")

    lines.extend(["", "## Benchmark Observations", ""])
    if benchmarks_seen:
        seen_ids: set[str] = set()
        for item in benchmarks_seen:
            if item["id"] in seen_ids:
                continue
            seen_ids.add(item["id"])
            lines.append(
                f"- **`{item['id']}`** — {item['title']} ({item['measurements_count']} measured data points)."
            )
    else:
        lines.append("No benchmark suites were executed during this window.")

    lines.extend(["", "## Failed Tasks", ""])
    if failed_runs or failed_tasks:
        for t in failed_tasks:
            lines.append(f"- `{t.id}` ({t.title}): {t.last_error or 'see execution history'}")
        for r in failed_runs:
            lines.append(
                f"- Run `{r.get('run_id')}` (`{r.get('task_id')}`): {r.get('error_message') or 'execution error'}"
            )
    else:
        lines.append("No failed tasks in this window.")

    lines.extend(["", "## Outstanding High-Priority Queue", ""])
    for t in sorted(pending_tasks, key=lambda x: (x.priority, x.id))[:8]:
        lines.append(f"- `[P{t.priority}]` `{t.id}` — {t.title} ({CATEGORY_LABELS.get(t.category, t.category)})")
    if not pending_tasks:
        lines.append("All registered tasks are completed.")
    lines.append("")

    markdown = "\n".join(lines)
    payload: dict[str, Any] = {
        "schema_version": 1,
        "report_type": "weekly",
        "week_key": week_key,
        "generated_at": ref.isoformat(),
        "window_runs": len(records),
        "completed_runs": len(completed_runs),
        "failed_runs": len(failed_runs),
        "tests_passed": total_passed,
        "tests_failed": total_failed,
        "total_duration_seconds": round(total_duration_s, 2),
        "registry_completed": len(completed_tasks),
        "registry_pending": len(pending_tasks),
        "registry_failed": len(failed_tasks),
        "registry_total": len(tasks),
        "benchmarks": benchmarks_seen,
        "markdown_file": md_path.name,
        "content_hash": _content_hash(markdown),
    }

    md_changed = _write_if_changed(md_path, markdown)
    json_changed = _write_if_changed(
        json_path,
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
    )
    return md_path, json_path, (md_changed or json_changed)
