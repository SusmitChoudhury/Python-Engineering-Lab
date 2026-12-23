"""Command-line interface for Python Engineering Lab."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime

from lab.benchmark import run_benchmark_by_id
from lab.config import REGISTRY_PATH
from lab.executor import execute_task, run_next_eligible
from lab.exporter import export_dashboard_data
from lab.github_integration import (
    GitHubAPIError,
    GitHubClient,
    build_pr_body,
    detect_meaningful_changes,
)
from lab.history import get_recent_records, load_history, summarize_history
from lab.notifier import notify_daily_run, notify_pipeline_failure, notify_weekly_summary
from lab.readme_sync import sync_readme
from lab.registry import load_registry, save_registry, validate_registry
from lab.reporter import generate_weekly_report


def _print_json(data: object) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False))


def cmd_validate(_args: argparse.Namespace) -> int:
    _, tasks = load_registry(REGISTRY_PATH)
    errors = validate_registry(tasks, check_files_exist=True)
    if errors:
        _print_json({"valid": False, "error_count": len(errors), "errors": errors})
        return 1
    _print_json({"valid": True, "task_count": len(tasks)})
    return 0


def cmd_status(_args: argparse.Namespace) -> int:
    _, tasks = load_registry(REGISTRY_PATH)
    history = load_history()
    _print_json(
        {
            "registry": {
                "total": len(tasks),
                "completed": sum(1 for t in tasks if t.status == "completed"),
                "pending": sum(1 for t in tasks if t.status == "pending"),
                "failed": sum(1 for t in tasks if t.status == "failed"),
            },
            "history": summarize_history(history),
        }
    )
    return 0


def cmd_run_next(args: argparse.Namespace) -> int:
    record = run_next_eligible(
        trigger=args.trigger,
        run_date_utc=args.run_date,
        force=args.force,
        dry_run=args.dry_run,
        skip_benchmark=args.skip_benchmark,
    )
    if record is None:
        _print_json({"status": "noop", "message": "No eligible task to execute."})
        return 0
    _print_json(record.to_dict())
    if args.notify and not args.dry_run:
        res = notify_daily_run(record.to_dict(), pr_url=args.pr_url, report_url=args.report_url)
        print(json.dumps({"notification": res.to_dict()}), file=sys.stderr)
    return 0 if record.status in {"completed", "skipped"} else 1


def cmd_run_task(args: argparse.Namespace) -> int:
    meta, tasks = load_registry(REGISTRY_PATH)
    errors = validate_registry(tasks, check_files_exist=True)
    if errors:
        _print_json({"valid": False, "errors": errors})
        return 1
    target = next((t for t in tasks if t.id == args.task_id), None)
    if target is None:
        print(f"Task ID {args.task_id!r} not found.", file=sys.stderr)
        return 2
    record = execute_task(
        target,
        trigger=args.trigger,
        run_date_utc=args.run_date,
        skip_benchmark=args.skip_benchmark,
        persist_history=True,
    )
    meta["updated_at"] = datetime.now(UTC).isoformat()
    save_registry(meta, tasks, path=REGISTRY_PATH)
    _print_json(record.to_dict())
    return 0 if record.status == "completed" else 1


def cmd_benchmark(args: argparse.Namespace) -> int:
    from benchmarks.runner import BENCHMARK_SUITES

    ids = sorted(BENCHMARK_SUITES) if args.all else [args.id]
    results = []
    for bench_id in ids:
        if not bench_id:
            print("Provide --id <benchmark_id> or --all", file=sys.stderr)
            return 2
        suite = run_benchmark_by_id(bench_id)
        results.append(
            {
                "id": suite["id"],
                "title": suite["title"],
                "measurements_count": len(suite["measurements"]),
                "report_paths": suite["report_paths"],
            }
        )
    _print_json({"benchmarks_run": results})
    return 0


def cmd_weekly(args: argparse.Namespace) -> int:
    _, tasks = load_registry(REGISTRY_PATH)
    history = load_history()
    window = get_recent_records(history, days=args.days)
    md_path, json_path, changed = generate_weekly_report(window, tasks)
    result = {
        "markdown_path": str(md_path),
        "json_path": str(json_path),
        "changed": changed,
        "window_runs": len(window),
    }
    if args.notify:
        weekly_data = json.loads(json_path.read_text(encoding="utf-8"))
        notif = notify_weekly_summary(weekly_data, pr_url=args.pr_url)
        result["notification"] = notif.to_dict()
    _print_json(result)
    return 0


def cmd_export(_args: argparse.Namespace) -> int:
    manifest = export_dashboard_data()
    _print_json(manifest)
    return 0


def cmd_sync_readme(_args: argparse.Namespace) -> int:
    changed = sync_readme()
    _print_json({"readme_updated": changed})
    return 0


def cmd_notify(args: argparse.Namespace) -> int:
    if args.kind == "failure":
        res = notify_pipeline_failure(
            stage=args.stage or "unspecified",
            detail=args.detail or "Workflow reported a failure.",
        )
    elif args.kind == "daily":
        history = load_history()
        latest = history[0] if history else None
        res = notify_daily_run(latest, pr_url=args.pr_url, report_url=args.report_url)
    elif args.kind == "weekly":
        _, tasks = load_registry(REGISTRY_PATH)
        history = load_history()
        window = get_recent_records(history, days=7)
        _, json_path, _ = generate_weekly_report(window, tasks)
        weekly_data = json.loads(json_path.read_text(encoding="utf-8"))
        res = notify_weekly_summary(weekly_data, pr_url=args.pr_url)
    else:
        print(f"Unsupported notification kind: {args.kind}", file=sys.stderr)
        return 2
    _print_json(res.to_dict())
    return 0


def cmd_github_pr(args: argparse.Namespace) -> int:
    history = load_history()
    latest = history[0] if history else {"task_id": "LAB", "task_title": "Automated Lab Update"}
    changed = detect_meaningful_changes()
    client = GitHubClient()
    try:
        outcome = client.create_or_get_pull_request(
            head_branch=args.head,
            base_branch=args.base,
            title=args.title or f"lab: {latest.get('task_id')} — {latest.get('task_title')}",
            body=args.body or build_pr_body(latest, changed),
        )
        _print_json(
            {
                "action": outcome["action"],
                "url": outcome["pr"].get("html_url"),
                "number": outcome["pr"].get("number"),
            }
        )
        return 0
    except GitHubAPIError as exc:
        _print_json({"action": "error", "error": str(exc)})
        return 1


def cmd_animate(args: argparse.Namespace) -> int:
    from pathlib import Path

    from lab.visualizer_pygame import run_pygame_visualizer

    gif_out = Path(args.export_gif) if args.export_gif else None
    result = run_pygame_visualizer(export_gif=gif_out, frames=args.frames, fps=args.fps)
    _print_json({"animated": True, "gif_path": str(result) if result else None})
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m lab",
        description="Python Engineering Lab autonomous execution and reporting CLI.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate", help="Validate task registry schema and safety bounds.")
    p_val.set_defaults(func=cmd_validate)

    p_stat = sub.add_parser("status", help="Show registry and execution history summary.")
    p_stat.set_defaults(func=cmd_status)

    p_next = sub.add_parser("run-next", help="Execute the next eligible engineering task.")
    p_next.add_argument("--trigger", default="manual", choices=["manual", "scheduled", "workflow_dispatch", "seed"])
    p_next.add_argument("--run-date", default=None, help="UTC date override YYYY-MM-DD.")
    p_next.add_argument("--force", action="store_true", help="Ignore same-day dedup guard.")
    p_next.add_argument("--dry-run", action="store_true", help="Select task without executing.")
    p_next.add_argument("--skip-benchmark", action="store_true")
    p_next.add_argument("--notify", action="store_true")
    p_next.add_argument("--pr-url", default=None)
    p_next.add_argument("--report-url", default=None)
    p_next.set_defaults(func=cmd_run_next)

    p_task = sub.add_parser("run-task", help="Execute a specific task by ID.")
    p_task.add_argument("task_id")
    p_task.add_argument("--trigger", default="manual")
    p_task.add_argument("--run-date", default=None)
    p_task.add_argument("--skip-benchmark", action="store_true")
    p_task.set_defaults(func=cmd_run_task)

    p_bench = sub.add_parser("benchmark", help="Run repeatable benchmark suite(s).")
    p_bench.add_argument("--id", default=None)
    p_bench.add_argument("--all", action="store_true")
    p_bench.set_defaults(func=cmd_benchmark)

    p_week = sub.add_parser("weekly", help="Generate consolidated weekly report.")
    p_week.add_argument("--days", type=int, default=7)
    p_week.add_argument("--notify", action="store_true")
    p_week.add_argument("--pr-url", default=None)
    p_week.set_defaults(func=cmd_weekly)

    p_exp = sub.add_parser("export", help="Export static JSON datasets for Next.js dashboard.")
    p_exp.set_defaults(func=cmd_export)

    p_rm = sub.add_parser("sync-readme", help="Sync verified metrics into README.md markers.")
    p_rm.set_defaults(func=cmd_sync_readme)

    p_not = sub.add_parser("notify", help="Send a deduplicated email notification if configured.")
    p_not.add_argument("--kind", required=True, choices=["daily", "failure", "weekly"])
    p_not.add_argument("--stage", default=None)
    p_not.add_argument("--detail", default=None)
    p_not.add_argument("--pr-url", default=None)
    p_not.add_argument("--report-url", default=None)
    p_not.set_defaults(func=cmd_notify)

    p_pr = sub.add_parser("github-pr", help="Create or reuse a reviewable GitHub Pull Request.")
    p_pr.add_argument("--head", required=True)
    p_pr.add_argument("--base", default="main")
    p_pr.add_argument("--title", default=None)
    p_pr.add_argument("--body", default=None)
    p_pr.set_defaults(func=cmd_github_pr)

    p_anim = sub.add_parser("animate", help="Launch Pygame live visualizer or export animated GIF.")
    p_anim.add_argument("--export-gif", default=None, help="Headless GIF output path.")
    p_anim.add_argument("--frames", type=int, default=84)
    p_anim.add_argument("--fps", type=int, default=14)
    p_anim.set_defaults(func=cmd_animate)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))
