"""Export verified repository state into static JSON datasets for the Next.js dashboard."""

from __future__ import annotations

import ast
import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from lab.config import (
    BENCHMARK_REPORTS_DIR,
    DAILY_REPORTS_DIR,
    HISTORY_PATH,
    REGISTRY_PATH,
    REPO_ROOT,
    WEB_PUBLIC_CHARTS_DIR,
    WEB_PUBLIC_DATA_DIR,
    WEEKLY_REPORTS_DIR,
    atomic_write_json,
    load_email_config,
    load_github_config,
    load_lab_config,
    safe_resolve_path,
)
from lab.history import load_history, summarize_history
from lab.models import CATEGORY_LABELS, VALID_CATEGORIES
from lab.registry import load_registry


def _extract_experiment_meta(script_path: Path) -> dict[str, Any]:
    """Safely parse EXPERIMENT_META literal and docstring via AST without executing code."""
    source = script_path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(script_path))
    docstring = ast.get_docstring(tree) or ""
    meta: dict[str, Any] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "EXPERIMENT_META":
                    try:
                        parsed = ast.literal_eval(node.value)
                        if isinstance(parsed, dict):
                            meta = parsed
                    except (ValueError, TypeError):
                        pass
    return {"meta": meta, "docstring": docstring, "source": source, "line_count": len(source.splitlines())}


def _load_json_files(directory: Path) -> list[dict[str, Any]]:
    if not directory.exists():
        return []
    items: list[dict[str, Any]] = []
    for path in sorted(directory.glob("*.json"), reverse=True):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(payload, dict):
                items.append(payload)
        except json.JSONDecodeError:
            continue
    return items


def _read_markdown_safe(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8")


def _extract_test_file_from_command(test_command: str) -> str:
    for token in test_command.split():
        if token.startswith("tests/"):
            return token.split("::", 1)[0]
    return ""


def export_dashboard_data(
    output_dir: Path = WEB_PUBLIC_DATA_DIR,
    charts_out_dir: Path = WEB_PUBLIC_CHARTS_DIR,
    registry_path: Path = REGISTRY_PATH,
    history_path: Path = HISTORY_PATH,
) -> dict[str, Any]:
    """Generate all static JSON files consumed by the Netlify-hosted Next.js frontend."""
    output_dir.mkdir(parents=True, exist_ok=True)
    charts_out_dir.mkdir(parents=True, exist_ok=True)

    lab_cfg = load_lab_config()
    _, tasks = load_registry(registry_path)
    history = load_history(history_path)
    history_summary = summarize_history(history)
    generated_at = datetime.now(UTC).isoformat()

    # Load benchmark suites and mirror PNG charts
    benchmarks: list[dict[str, Any]] = []
    if BENCHMARK_REPORTS_DIR.exists():
        for chart_file in BENCHMARK_REPORTS_DIR.glob("*.png"):
            target = charts_out_dir / chart_file.name
            if not target.exists() or chart_file.stat().st_mtime > target.stat().st_mtime:
                shutil.copy2(chart_file, target)
        for item in _load_json_files(BENCHMARK_REPORTS_DIR):
            md_path = BENCHMARK_REPORTS_DIR / f"{item.get('id', '')}.md"
            benchmarks.append(
                {
                    **item,
                    "markdown": _read_markdown_safe(md_path),
                }
            )
    benchmarks.sort(key=lambda b: str(b.get("executed_at", "")), reverse=True)

    # Index latest execution per task_id
    latest_run_by_task: dict[str, dict[str, Any]] = {}
    for rec in history:
        tid = str(rec.get("task_id", ""))
        if tid and tid not in latest_run_by_task:
            latest_run_by_task[tid] = rec

    # Build lightweight Experiment Library index + lazy per-experiment source JSON files
    details_dir = output_dir / "details"
    details_dir.mkdir(parents=True, exist_ok=True)
    experiments: list[dict[str, Any]] = []
    for task in tasks:
        script_path = safe_resolve_path(task.execution_script, REPO_ROOT)
        extracted: dict[str, Any] = (
            _extract_experiment_meta(script_path)
            if script_path.is_file()
            else {"meta": {}, "docstring": "", "source": "", "line_count": 0}
        )
        meta: dict[str, Any] = dict(extracted["meta"])
        latest_run = latest_run_by_task.get(task.id)
        test_file = _extract_test_file_from_command(task.test_command)

        atomic_write_json(
            details_dir / f"{task.id}.json",
            {"id": task.id, "source_code": extracted["source"]},
        )

        experiments.append(
            {
                "id": task.id,
                "title": task.title,
                "category": task.category,
                "category_label": CATEGORY_LABELS.get(task.category, task.category),
                "description": task.description,
                "module": task.module,
                "execution_script": task.execution_script,
                "test_file": test_file,
                "test_command": task.test_command,
                "dependencies": task.dependencies,
                "priority": task.priority,
                "status": task.status,
                "benchmark_id": task.benchmark_id,
                "last_executed_at": task.last_executed_at,
                "last_duration_ms": task.last_duration_ms,
                "attempts": task.attempts,
                "line_count": extracted["line_count"],
                "problem_statement": meta.get("problem_statement", task.description),
                "explanation": meta.get("explanation", extracted["docstring"]),
                "time_complexity": meta.get("time_complexity", "See implementation notes"),
                "space_complexity": meta.get("space_complexity", "See implementation notes"),
                "applications": meta.get("applications", []),
                "limitations": meta.get("limitations", []),
                "example_input": meta.get("example_input", ""),
                "example_output": meta.get("example_output", ""),
                "latest_run": (
                    {
                        "run_id": latest_run.get("run_id"),
                        "status": latest_run.get("status"),
                        "started_at": latest_run.get("started_at"),
                        "duration_ms": latest_run.get("duration_ms"),
                        "tests_passed": latest_run.get("tests_passed", 0),
                        "tests_failed": latest_run.get("tests_failed", 0),
                        "tests_skipped": latest_run.get("tests_skipped", 0),
                        "tests_total": latest_run.get("tests_total", 0),
                        "metrics": (latest_run.get("experiment_output") or {}).get("metrics", {}),
                        "observations": (latest_run.get("experiment_output") or {}).get("observations", []),
                        "report_md_path": latest_run.get("report_md_path"),
                    }
                    if latest_run
                    else None
                ),
            }
        )

    # Reports collection (daily, weekly, benchmark)
    daily_reports: list[dict[str, Any]] = []
    for item in _load_json_files(DAILY_REPORTS_DIR):
        md_name = str(item.get("markdown_file", ""))
        md_content = _read_markdown_safe(DAILY_REPORTS_DIR / md_name) if md_name else ""
        daily_reports.append({**item, "markdown": md_content})
    daily_reports.sort(key=lambda r: str(r.get("execution_date", "")), reverse=True)

    weekly_reports: list[dict[str, Any]] = []
    for item in _load_json_files(WEEKLY_REPORTS_DIR):
        md_name = str(item.get("markdown_file", ""))
        md_content = _read_markdown_safe(WEEKLY_REPORTS_DIR / md_name) if md_name else ""
        weekly_reports.append({**item, "markdown": md_content})
    weekly_reports.sort(key=lambda r: str(r.get("generated_at", "")), reverse=True)

    # Category breakdown computed from real tasks
    categories_summary: list[dict[str, Any]] = []
    for cat in VALID_CATEGORIES:
        cat_tasks = [t for t in tasks if t.category == cat]
        categories_summary.append(
            {
                "id": cat,
                "label": CATEGORY_LABELS[cat],
                "total": len(cat_tasks),
                "completed": sum(1 for t in cat_tasks if t.status == "completed"),
                "pending": sum(1 for t in cat_tasks if t.status == "pending"),
                "failed": sum(1 for t in cat_tasks if t.status == "failed"),
            }
        )

    completed_count = sum(1 for t in tasks if t.status == "completed")
    pending_count = sum(1 for t in tasks if t.status == "pending")
    failed_count = sum(1 for t in tasks if t.status == "failed")

    overview = {
        "generated_at": generated_at,
        "metrics": {
            "total_experiments": len(tasks),
            "completed_experiments": completed_count,
            "pending_experiments": pending_count,
            "failed_experiments": failed_count,
            "successful_runs": history_summary["successful_runs"],
            "failed_runs": history_summary["failed_runs"],
            "total_runs": history_summary["total_runs"],
            "success_rate_pct": history_summary["success_rate_pct"],
            "total_tests_passed": history_summary["total_tests_passed"],
            "total_tests_failed": history_summary["total_tests_failed"],
            "benchmark_suites": len(benchmarks),
            "reports_generated": len(daily_reports) + len(weekly_reports) + len(benchmarks),
        },
        "categories": categories_summary,
        "recent_activity": [
            {
                "run_id": r.get("run_id"),
                "task_id": r.get("task_id"),
                "task_title": r.get("task_title"),
                "category": r.get("category"),
                "category_label": CATEGORY_LABELS.get(str(r.get("category")), str(r.get("category"))),
                "status": r.get("status"),
                "trigger": r.get("trigger"),
                "started_at": r.get("started_at"),
                "duration_ms": r.get("duration_ms"),
                "tests_passed": r.get("tests_passed", 0),
                "tests_total": r.get("tests_total", 0),
                "report_md_path": r.get("report_md_path"),
            }
            for r in history[:10]
        ],
        "latest_benchmarks": [
            {
                "id": b.get("id"),
                "title": b.get("title"),
                "category": b.get("category"),
                "executed_at": b.get("executed_at"),
                "chart_web_path": b.get("chart_web_path"),
                "fastest": (
                    min(b["measurements"], key=lambda m: float(m["mean_ms"]))
                    if b.get("measurements")
                    else None
                ),
                "slowest": (
                    max(b["measurements"], key=lambda m: float(m["mean_ms"]))
                    if b.get("measurements")
                    else None
                ),
                "measurements_count": len(b.get("measurements", [])),
            }
            for b in benchmarks[:4]
        ],
    }

    # Documentation bundle (real Markdown files from repository)
    docs_payload = {
        "generated_at": generated_at,
        "sections": [
            {
                "id": "readme",
                "title": "Project Overview & Setup",
                "filename": "README.md",
                "content": _read_markdown_safe(REPO_ROOT / "README.md"),
            },
            {
                "id": "contributing",
                "title": "Contribution Guidelines",
                "filename": "CONTRIBUTING.md",
                "content": _read_markdown_safe(REPO_ROOT / "CONTRIBUTING.md"),
            },
            {
                "id": "architecture",
                "title": "Architecture Reference",
                "filename": "docs/ARCHITECTURE.md",
                "content": _read_markdown_safe(REPO_ROOT / "docs" / "ARCHITECTURE.md"),
            },
        ],
    }

    # Settings snapshot (strictly NON-SECRET boolean status only!)
    email_cfg = load_email_config()
    gh_cfg = load_github_config()
    settings_payload = {
        "generated_at": generated_at,
        "project_name": lab_cfg["project_name"],
        "version": lab_cfg["version"],
        "schedule": lab_cfg["schedule"],
        "execution": lab_cfg["execution"],
        "hosting": lab_cfg["hosting"],
        "automation_identity": lab_cfg["automation_identity"],
        "notifications": {
            "provider": lab_cfg["notifications"]["provider"],
            "smtp_host": lab_cfg["notifications"]["smtp_host"],
            "smtp_port": lab_cfg["notifications"]["smtp_port"],
            "required_secrets": lab_cfg["notifications"]["required_secrets"],
            "configured_in_export_env": email_cfg.is_configured,
            "missing_secret_names": email_cfg.missing_keys(),
            "rules": {
                "notify_on_success_when_task_executed": lab_cfg["notifications"]["notify_on_success_when_task_executed"],
                "notify_on_noop": lab_cfg["notifications"]["notify_on_noop"],
                "notify_on_failure": lab_cfg["notifications"]["notify_on_failure"],
                "notify_weekly_summary": lab_cfg["notifications"]["notify_weekly_summary"],
            },
        },
        "github": {
            "configured_in_export_env": gh_cfg.is_configured,
            "repository_set": bool(gh_cfg.repository),
            "bot_name": gh_cfg.bot_name,
        },
    }

    manifest = {
        "schema_version": 1,
        "generated_at": generated_at,
        "counts": {
            "experiments": len(experiments),
            "tasks": len(tasks),
            "executions": len(history),
            "benchmarks": len(benchmarks),
            "daily_reports": len(daily_reports),
            "weekly_reports": len(weekly_reports),
        },
    }

    atomic_write_json(output_dir / "manifest.json", manifest)
    atomic_write_json(output_dir / "overview.json", overview)
    atomic_write_json(output_dir / "experiments.json", {"generated_at": generated_at, "items": experiments})
    atomic_write_json(output_dir / "tasks.json", {"generated_at": generated_at, "items": [t.to_dict() for t in tasks]})
    atomic_write_json(output_dir / "benchmarks.json", {"generated_at": generated_at, "items": benchmarks})
    atomic_write_json(
        output_dir / "reports.json",
        {
            "generated_at": generated_at,
            "daily": daily_reports,
            "weekly": weekly_reports,
            "benchmarks": [
                {
                    "id": b.get("id"),
                    "title": b.get("title"),
                    "category": b.get("category"),
                    "executed_at": b.get("executed_at"),
                    "markdown_file": f"{b.get('id')}.md",
                    "markdown": b.get("markdown", ""),
                    "chart_web_path": b.get("chart_web_path"),
                }
                for b in benchmarks
            ],
        },
    )
    atomic_write_json(
        output_dir / "history.json",
        {"generated_at": generated_at, "summary": history_summary, "items": history},
    )
    atomic_write_json(output_dir / "docs.json", docs_payload)
    atomic_write_json(output_dir / "settings.json", settings_payload)
    return manifest
