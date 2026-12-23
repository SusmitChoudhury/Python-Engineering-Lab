"""Unit tests for the autonomous lab engine (registry, executor, history, notifier, reporter, github)."""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from lab.config import EmailConfig, GitHubConfig, redact_secrets, safe_resolve_path
from lab.executor import execute_task, parse_pytest_counts, validate_expected_output
from lab.exporter import export_dashboard_data
from lab.github_integration import GitHubAPIError, GitHubClient, build_pr_body
from lab.history import append_execution, load_history, summarize_history
from lab.models import TaskSpec
from lab.notifier import notify_daily_run, send_notification
from lab.registry import load_registry, select_next_task, validate_registry, validate_test_command


def test_engine_registry_is_valid() -> None:
    _, tasks = load_registry()
    errors = validate_registry(tasks, check_files_exist=True)
    assert errors == [], f"Unexpected registry errors: {errors}"
    assert len(tasks) >= 372


def test_engine_blocks_path_traversal_and_unsafe_commands() -> None:
    with pytest.raises(ValueError):
        safe_resolve_path("../outside.py")
    assert validate_test_command("pytest tests/test_algorithms.py -k sort") == []
    assert validate_test_command("rm -rf /") != []
    assert validate_test_command("pytest tests/a.py; echo bad") != []


def test_engine_prioritization_retry_and_dedup() -> None:
    t1 = TaskSpec(
        id="DS-001", title="First", category="data_structures", description="d",
        module="m", execution_script="experiments/data_structures/stack.py",
        test_command="pytest tests/test_data_structures.py", priority=20, status="pending",
    )
    t2 = TaskSpec(
        id="AL-001", title="Second", category="algorithms", description="d",
        module="m", execution_script="experiments/algorithms/searching.py",
        test_command="pytest tests/test_algorithms.py", priority=5, status="failed",
        attempts=1, max_retries=2,
    )
    picked = select_next_task([t1, t2], run_date_utc="2026-12-23")
    assert picked is not None and picked.id == "AL-001"
    picked_dedup = select_next_task(
        [t1, t2],
        completed_or_attempted_keys={"AL-001:2026-12-23"},
        run_date_utc="2026-12-23",
    )
    assert picked_dedup is not None and picked_dedup.id == "DS-001"


def test_engine_executor_never_marks_failed_task_completed(tmp_path: Path) -> None:
    bad_script = tmp_path / "fail.py"
    bad_script.write_text("import sys; sys.stderr.write('boom'); sys.exit(2)\n", encoding="utf-8")
    task = TaskSpec(
        id="TS-999",
        title="Failing Task",
        category="automation",
        description="Should fail safely.",
        module="tmp.fail",
        execution_script=str(bad_script.name),
        test_command="pytest tests/test_automation.py",
        max_retries=0,
        timeout_seconds=10,
    )
    rec = execute_task(
        task,
        trigger="manual",
        repo_root=tmp_path,
        reports_dir=tmp_path / "reports",
        history_path=tmp_path / "history.json",
        persist_history=True,
    )
    assert rec.status == "failed"
    assert task.status == "failed"
    assert rec.exit_code == 2
    assert (tmp_path / "reports").exists()
    assert len(load_history(tmp_path / "history.json")) == 1


def test_engine_executor_timeout_handled(tmp_path: Path) -> None:
    slow_script = tmp_path / "slow.py"
    slow_script.write_text("import time; time.sleep(5)\n", encoding="utf-8")
    task = TaskSpec(
        id="TS-998",
        title="Timeout Task",
        category="automation",
        description="Should time out.",
        module="tmp.slow",
        execution_script="slow.py",
        test_command="pytest tests/test_automation.py",
        max_retries=0,
        timeout_seconds=1,
    )
    rec = execute_task(
        task,
        trigger="manual",
        repo_root=tmp_path,
        reports_dir=tmp_path / "reports",
        history_path=tmp_path / "history.json",
        persist_history=False,
    )
    assert rec.status == "failed"
    assert rec.exit_code == 124
    assert "timed out" in (rec.error_message or "").lower()


def test_engine_pytest_parser_and_output_validator() -> None:
    assert parse_pytest_counts("5 passed, 1 skipped in 0.12s") == (5, 0, 1, 6)
    assert parse_pytest_counts("2 failed, 3 passed in 0.44s") == (3, 2, 0, 5)
    errs = validate_expected_output({"status": "ok"}, {"status": "ok", "required_keys": ["metrics"]})
    assert errs and "metrics" in errs[0]


def test_engine_secret_redaction(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LAB_EMAIL_APP_PASSWORD", "super-secret-value")
    assert "super-secret-value" not in redact_secrets("failed login with super-secret-value!")


def test_engine_notifier_unconfigured_noop_and_dedup(tmp_path: Path) -> None:
    log_file = tmp_path / "notif.json"
    empty_cfg = EmailConfig(sender="", app_password="", recipient="")
    res_unconf = send_notification(
        kind="daily", subject="Test", rows=[("A", "1")], dedup_key="k1",
        email_config=empty_cfg, log_path=log_file,
    )
    assert res_unconf.sent is False and res_unconf.status == "not_configured"

    noop_res = notify_daily_run(None, email_config=empty_cfg, log_path=log_file)
    assert noop_res.status == "noop_skipped"

    configured = EmailConfig(sender="bot@example.com", app_password="pw", recipient="ops@example.com")
    fake_smtp = MagicMock()
    cm = MagicMock()
    cm.__enter__.return_value = fake_smtp
    cm.__exit__.return_value = False
    factory = MagicMock(return_value=cm)

    sent = send_notification(
        kind="daily", subject="Lab OK", rows=[("Status", "OK")], dedup_key="run-1",
        email_config=configured, log_path=log_file, smtp_factory=factory,
    )
    assert sent.sent is True and sent.status == "sent"
    dup = send_notification(
        kind="daily", subject="Lab OK", rows=[("Status", "OK")], dedup_key="run-1",
        email_config=configured, log_path=log_file, smtp_factory=factory,
    )
    assert dup.sent is False and dup.status == "duplicate_skipped"
    assert fake_smtp.send_message.call_count == 1
    assert "ops@example.com" not in log_file.read_text(encoding="utf-8")


def test_engine_github_client_pr_dedup_and_rate_limit() -> None:
    session = MagicMock()
    resp_list = MagicMock(status_code=200, headers={}, text="[]")
    resp_list.json.return_value = [{"number": 7, "html_url": "https://github.com/o/r/pull/7"}]
    session.request.return_value = resp_list

    client = GitHubClient(
        config=GitHubConfig(token="tok", repository="o/r", bot_name="bot", bot_email="b@users.noreply.github.com"),
        session=session,
    )
    outcome = client.create_or_get_pull_request(head_branch="lab/task-ds-001", title="t", body="b")
    assert outcome["action"] == "reused_existing"
    assert outcome["pr"]["number"] == 7

    rate_resp = MagicMock(status_code=403, headers={"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "999"}, text="")
    session.request.return_value = rate_resp
    with pytest.raises(GitHubAPIError, match="rate limit"):
        client.list_open_pull_requests()

    body = build_pr_body({"task_id": "DS-001", "task_title": "Stack", "status": "completed", "tests_passed": 2, "tests_failed": 0, "tests_skipped": 0, "duration_ms": 500})
    assert "DS-001" in body and "python-engineering-lab-bot" in body


def test_engine_history_summary_and_export(tmp_path: Path) -> None:
    hp = tmp_path / "hist.json"
    append_execution({"run_id": "r1", "dedup_key": "DS-001:2026-12-23", "status": "completed", "duration_ms": 100, "tests_passed": 4, "tests_failed": 0, "started_at": "2026-12-23T03:47:00+00:00"}, path=hp)
    append_execution({"run_id": "r1", "dedup_key": "DS-001:2026-12-23", "status": "completed", "duration_ms": 100, "tests_passed": 4, "tests_failed": 0, "started_at": "2026-12-23T03:47:00+00:00"}, path=hp)
    summary = summarize_history(load_history(hp))
    assert summary["total_runs"] == 1
    assert summary["successful_runs"] == 1

    manifest = export_dashboard_data(
        output_dir=tmp_path / "data",
        charts_out_dir=tmp_path / "charts",
        history_path=hp,
    )
    assert manifest["counts"]["experiments"] >= 372
    assert (tmp_path / "data" / "overview.json").is_file()
    assert (tmp_path / "data" / "details").is_dir()
    assert sys.version_info >= (3, 11)
