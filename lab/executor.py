"""Safe subprocess task executor with retries, timeouts, validation, and recovery."""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from lab.benchmark import capture_environment, run_benchmark_by_id
from lab.config import (
    DAILY_REPORTS_DIR,
    HISTORY_PATH,
    REGISTRY_PATH,
    REPO_ROOT,
    load_lab_config,
    redact_secrets,
    safe_resolve_path,
)
from lab.history import append_execution, get_dedup_keys, load_history
from lab.models import ExecutionRecord, TaskSpec
from lab.registry import (
    RegistryValidationError,
    load_registry,
    save_registry,
    select_next_task,
    validate_registry,
)
from lab.reporter import generate_daily_report

PYTEST_SUMMARY_RE = re.compile(
    r"(?:(?P<passed>\d+)\s+passed)?[,\s]*"
    r"(?:(?P<failed>\d+)\s+failed)?[,\s]*"
    r"(?:(?P<errors>\d+)\s+error(?:s)?)?[,\s]*"
    r"(?:(?P<skipped>\d+)\s+skipped)?"
)


def parse_pytest_counts(output: str) -> tuple[int, int, int, int]:
    """Extract (passed, failed, skipped, total) counts from pytest summary output."""
    passed = 0
    failed = 0
    skipped = 0
    for line in reversed(output.splitlines()):
        stripped = line.strip()
        if any(k in stripped for k in (" passed", " failed", " error", " skipped")):
            m_pass = re.search(r"(\d+)\s+passed", stripped)
            m_fail = re.search(r"(\d+)\s+failed", stripped)
            m_err = re.search(r"(\d+)\s+error", stripped)
            m_skip = re.search(r"(\d+)\s+skipped", stripped)
            if m_pass or m_fail or m_err or m_skip:
                passed = int(m_pass.group(1)) if m_pass else 0
                failed = (int(m_fail.group(1)) if m_fail else 0) + (
                    int(m_err.group(1)) if m_err else 0
                )
                skipped = int(m_skip.group(1)) if m_skip else 0
                break
    return passed, failed, skipped, passed + failed + skipped


def _extract_json_payload(stdout: str) -> dict[str, Any]:
    """Parse structured JSON emitted by an experiment script."""
    text = stdout.strip()
    if not text:
        return {}
    try:
        parsed = json.loads(text)
        return parsed if isinstance(parsed, dict) else {"value": parsed}
    except json.JSONDecodeError:
        pass
    # Fallback: last non-empty JSON object line
    for line in reversed(text.splitlines()):
        candidate = line.strip()
        if candidate.startswith("{") and candidate.endswith("}"):
            try:
                parsed = json.loads(candidate)
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                continue
    return {}


def validate_expected_output(payload: dict[str, Any], expected: dict[str, Any]) -> list[str]:
    """Check experiment output dictionary against task expected_output contract."""
    errors: list[str] = []
    if not expected:
        return errors
    if not payload:
        return ["Experiment did not emit valid structured JSON output."]
    if "status" in expected and payload.get("status") != expected["status"]:
        errors.append(
            f"Expected status={expected['status']!r}, got {payload.get('status')!r}"
        )
    for key in expected.get("required_keys", []):
        if key not in payload:
            errors.append(f"Missing required output key: {key!r}")
    for key in expected.get("required_metric_keys", []):
        metrics = payload.get("metrics", {})
        if not isinstance(metrics, dict) or key not in metrics:
            errors.append(f"Missing required metrics key: {key!r}")
    return errors


def _truncate(text: str, limit: int = 1600) -> str:
    cleaned = redact_secrets(text or "").strip()
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[:limit] + "\n... [truncated]"


def execute_task(
    task: TaskSpec,
    *,
    trigger: str = "manual",
    run_date_utc: str | None = None,
    skip_benchmark: bool = False,
    repo_root: Path = REPO_ROOT,
    reports_dir: Path = DAILY_REPORTS_DIR,
    history_path: Path = HISTORY_PATH,
    persist_history: bool = True,
) -> ExecutionRecord:
    """Execute one task safely with retries, timeout, validation, pytest, and report generation."""
    cfg = load_lab_config()
    exec_cfg = cfg.get("execution", {})
    retry_backoff = float(exec_cfg.get("retry_backoff_seconds", 2))
    pytest_timeout = int(exec_cfg.get("pytest_timeout_seconds", 180))

    started_dt = datetime.now(UTC)
    date_key = run_date_utc or started_dt.strftime("%Y-%m-%d")
    run_id = f"{date_key}-{task.id.lower()}-{uuid.uuid4().hex[:6]}"
    dedup_key = f"{task.id}:{date_key}"
    script_path = safe_resolve_path(task.execution_script, repo_root)

    env_meta = capture_environment()
    total_start = time.perf_counter_ns()
    attempts = 0
    max_attempts = max(1, task.max_retries + 1)
    exit_code = 1
    stdout_text = ""
    stderr_text = ""
    error_message: str | None = None
    exp_payload: dict[str, Any] = {}
    validation_errors: list[str] = []

    while attempts < max_attempts:
        attempts += 1
        try:
            sub_env = os.environ.copy()
            existing_py = sub_env.get("PYTHONPATH", "")
            sub_env["PYTHONPATH"] = (
                f"{repo_root}{os.pathsep}{existing_py}" if existing_py else str(repo_root)
            )
            proc = subprocess.run(
                [sys.executable, str(script_path)],
                cwd=str(repo_root),
                env=sub_env,
                capture_output=True,
                text=True,
                timeout=task.timeout_seconds,
                shell=False,
                check=False,
            )
            exit_code = proc.returncode
            stdout_text = proc.stdout
            stderr_text = proc.stderr
            if exit_code == 0:
                exp_payload = _extract_json_payload(stdout_text)
                validation_errors = validate_expected_output(exp_payload, task.expected_output)
                error_message = None if not validation_errors else "; ".join(validation_errors)
                break
            error_message = f"Script exited with code {exit_code}: {_truncate(stderr_text, 400)}"
        except subprocess.TimeoutExpired:
            exit_code = 124
            error_message = f"Execution timed out after {task.timeout_seconds}s"
        except OSError as exc:
            exit_code = 126
            error_message = f"OS error executing script: {exc}"

        if attempts < max_attempts:
            time.sleep(min(retry_backoff * attempts, 10.0))

    # Run targeted pytest verification only if script succeeded and passed schema validation
    tests_passed = 0
    tests_failed = 0
    tests_skipped = 0
    tests_total = 0
    if exit_code == 0 and not validation_errors:
        tokens = shlex.split(task.test_command)
        # Always invoke pytest using current interpreter to guarantee environment consistency
        if tokens[0] == "pytest":
            pytest_cmd = [sys.executable, "-m", "pytest", *tokens[1:]]
        else:
            pytest_cmd = [sys.executable, *tokens[1:]]
        try:
            sub_env = os.environ.copy()
            existing_py = sub_env.get("PYTHONPATH", "")
            sub_env["PYTHONPATH"] = (
                f"{repo_root}{os.pathsep}{existing_py}" if existing_py else str(repo_root)
            )
            test_proc = subprocess.run(
                pytest_cmd,
                cwd=str(repo_root),
                env=sub_env,
                capture_output=True,
                text=True,
                timeout=pytest_timeout,
                shell=False,
                check=False,
            )
            combined = (test_proc.stdout or "") + "\n" + (test_proc.stderr or "")
            tests_passed, tests_failed, tests_skipped, tests_total = parse_pytest_counts(combined)
            if test_proc.returncode != 0:
                exit_code = test_proc.returncode
                if tests_failed == 0:
                    tests_failed = 1
                error_message = f"Pytest verification failed (exit {test_proc.returncode}): {_truncate(combined, 600)}"
                stderr_text = (stderr_text + "\n" + test_proc.stdout + "\n" + test_proc.stderr).strip()
        except subprocess.TimeoutExpired:
            exit_code = 124
            tests_failed = 1
            error_message = f"Pytest verification timed out after {pytest_timeout}s"

    # Optional comparative benchmark suite
    benchmark_summary: dict[str, Any] | None = None
    if exit_code == 0 and not validation_errors and task.benchmark_id and not skip_benchmark:
        try:
            suite = run_benchmark_by_id(task.benchmark_id)
            benchmark_summary = {
                "id": suite["id"],
                "title": suite["title"],
                "category": suite["category"],
                "executed_at": suite["executed_at"],
                "chart_web_path": f"/charts/{suite['id']}.png",
                "measurements": suite["measurements"],
                "observations": suite.get("observations", []),
            }
        except Exception as exc:  # noqa: BLE001 — record failure honestly without faking success
            exit_code = 1
            error_message = f"Benchmark {task.benchmark_id!r} failed: {exc}"

    total_ms = (time.perf_counter_ns() - total_start) / 1_000_000.0
    finished_dt = datetime.now(UTC)
    final_status = "completed" if (exit_code == 0 and not validation_errors and tests_failed == 0) else "failed"

    record = ExecutionRecord(
        run_id=run_id,
        dedup_key=dedup_key,
        task_id=task.id,
        task_title=task.title,
        category=task.category,
        trigger=trigger,
        status=final_status,
        started_at=started_dt.isoformat(),
        finished_at=finished_dt.isoformat(),
        duration_ms=round(total_ms, 2),
        attempts=attempts,
        exit_code=exit_code,
        tests_passed=tests_passed,
        tests_failed=tests_failed,
        tests_skipped=tests_skipped,
        tests_total=tests_total,
        experiment_output=exp_payload,
        benchmark_summary=benchmark_summary,
        validation_errors=validation_errors,
        error_message=redact_secrets(error_message) if error_message else None,
        stdout_excerpt=_truncate(stdout_text, 1400),
        stderr_excerpt=_truncate(stderr_text, 1400),
        environment=env_meta,
    )

    # Update task tracking fields safely (never mark failed task completed!)
    task.status = final_status
    task.last_executed_at = finished_dt.isoformat()
    task.last_duration_ms = round(total_ms, 2)
    task.attempts += attempts
    task.last_error = record.error_message

    md_path, json_path, _ = generate_daily_report(task, record, output_dir=reports_dir)
    try:
        record.report_md_path = md_path.relative_to(repo_root).as_posix()
        record.report_json_path = json_path.relative_to(repo_root).as_posix()
    except ValueError:
        record.report_md_path = str(md_path)
        record.report_json_path = str(json_path)
    task.last_report_path = record.report_md_path

    if persist_history:
        append_execution(record.to_dict(), path=history_path)

    return record


def run_next_eligible(
    *,
    trigger: str = "scheduled",
    run_date_utc: str | None = None,
    force: bool = False,
    dry_run: bool = False,
    skip_benchmark: bool = False,
    registry_path: Path = REGISTRY_PATH,
    history_path: Path = HISTORY_PATH,
) -> ExecutionRecord | None:
    """Validate registry, select next eligible task, execute, and persist updates."""
    meta, tasks = load_registry(registry_path)
    errors = validate_registry(tasks, repo_root=REPO_ROOT, check_files_exist=True)
    if errors:
        raise RegistryValidationError("Registry validation failed:\n- " + "\n- ".join(errors))

    date_key = run_date_utc or datetime.now(UTC).strftime("%Y-%m-%d")
    history = load_history(history_path)
    dedup_keys = set() if force else get_dedup_keys(history)

    task = select_next_task(tasks, completed_or_attempted_keys=dedup_keys, run_date_utc=date_key)
    if task is None:
        return None

    if dry_run:
        return ExecutionRecord(
            run_id=f"dry-run-{task.id.lower()}",
            dedup_key=f"{task.id}:{date_key}",
            task_id=task.id,
            task_title=task.title,
            category=task.category,
            trigger=trigger,
            status="skipped",
            started_at=datetime.now(UTC).isoformat(),
            finished_at=datetime.now(UTC).isoformat(),
            duration_ms=0.0,
            attempts=0,
            exit_code=0,
            error_message="Dry run — execution skipped.",
            environment=capture_environment(),
        )

    record = execute_task(
        task,
        trigger=trigger,
        run_date_utc=date_key,
        skip_benchmark=skip_benchmark,
        history_path=history_path,
        persist_history=True,
    )
    meta["updated_at"] = datetime.now(UTC).isoformat()
    save_registry(meta, tasks, path=registry_path)
    return record
