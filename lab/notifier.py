"""Gmail SMTP notification engine with strict secret isolation and deduplication."""

from __future__ import annotations

import hashlib
import html
import json
import smtplib
from datetime import UTC, datetime
from email.message import EmailMessage
from pathlib import Path
from typing import Any

from lab.config import (
    NOTIFICATION_LOG_PATH,
    EmailConfig,
    atomic_write_json,
    load_email_config,
    redact_secrets,
)
from lab.models import NotificationResult


def _load_sent_hashes(path: Path = NOTIFICATION_LOG_PATH) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    return list(raw.get("sent", [])) if isinstance(raw, dict) else []


def _record_sent_hash(
    dedup_hash: str,
    kind: str,
    path: Path = NOTIFICATION_LOG_PATH,
) -> None:
    entries = _load_sent_hashes(path)
    entries.append(
        {
            "hash": dedup_hash,
            "kind": kind,
            "sent_at": datetime.now(UTC).isoformat(),
        }
    )
    # Retain last 200 entries; zero PII or email addresses stored
    atomic_write_json(path, {"schema_version": 1, "sent": entries[-200:]})


def compute_dedup_hash(kind: str, key: str) -> str:
    return hashlib.sha256(f"{kind}:{key}".encode()).hexdigest()


def _wrap_html(title: str, body_rows: list[tuple[str, str]], footer_note: str) -> str:
    rows_html = "".join(
        f"<tr><td style='padding:8px 12px;border-bottom:1px solid #DFDCD3;color:#52544E;font-size:13px;width:36%;'>{html.escape(k)}</td>"
        f"<td style='padding:8px 12px;border-bottom:1px solid #DFDCD3;color:#1F211E;font-size:13px;font-family:Consolas,monospace;'>{html.escape(v)}</td></tr>"
        for k, v in body_rows
    )
    return (
        "<!doctype html><html><body style='margin:0;padding:24px;background:#F6F3EC;font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif;color:#1F211E;'>"
        "<div style='max-width:640px;margin:0 auto;background:#FAF8F4;border:1px solid #D8D3C7;'>"
        "<div style='padding:20px 24px;border-bottom:2px solid #2E4A39;'>"
        "<div style='font-size:11px;letter-spacing:0.12em;text-transform:uppercase;color:#5E6B47;font-weight:600;'>Python Engineering Lab</div>"
        f"<h1 style='margin:6px 0 0;font-size:20px;font-weight:600;color:#1F211E;'>{html.escape(title)}</h1>"
        "</div>"
        f"<table style='width:100%;border-collapse:collapse;'>{rows_html}</table>"
        f"<div style='padding:14px 24px;background:#F2EFE7;color:#5A5C56;font-size:12px;'>{html.escape(footer_note)}</div>"
        "</div></body></html>"
    )


def send_notification(
    *,
    kind: str,
    subject: str,
    rows: list[tuple[str, str]],
    dedup_key: str,
    footer_note: str = "Automated notification from Python Engineering Lab.",
    email_config: EmailConfig | None = None,
    log_path: Path = NOTIFICATION_LOG_PATH,
    smtp_factory: Any = None,
) -> NotificationResult:
    """Deliver a deduplicated plain-text + HTML email via Gmail SMTP SSL.

    Returns cleanly without raising if SMTP secrets are absent or delivery fails.
    """
    cfg = email_config or load_email_config()
    if not cfg.is_configured:
        missing = ", ".join(cfg.missing_keys())
        return NotificationResult(
            sent=False,
            status="not_configured",
            kind=kind,
            reason=f"Email notifications are not configured (missing: {missing}).",
        )

    dedup_hash = compute_dedup_hash(kind, dedup_key)
    sent_entries = _load_sent_hashes(log_path)
    if any(item.get("hash") == dedup_hash for item in sent_entries):
        return NotificationResult(
            sent=False,
            status="duplicate_skipped",
            kind=kind,
            reason="Identical notification was already delivered.",
            dedup_hash=dedup_hash,
        )

    msg = EmailMessage()
    msg["Subject"] = redact_secrets(subject)
    msg["From"] = cfg.sender
    msg["To"] = cfg.recipient

    plain_lines = [subject, "=" * len(subject), ""]
    for label, value in rows:
        plain_lines.append(f"{label}: {redact_secrets(value)}")
    plain_lines.extend(["", footer_note])
    msg.set_content("\n".join(plain_lines))
    msg.add_alternative(
        _wrap_html(subject, [(k, redact_secrets(v)) for k, v in rows], footer_note),
        subtype="html",
    )

    try:
        client_factory = smtp_factory or smtplib.SMTP_SSL
        with client_factory(cfg.smtp_host, cfg.smtp_port, timeout=20) as smtp:
            smtp.login(cfg.sender, cfg.app_password)
            smtp.send_message(msg)
    except Exception as exc:  # noqa: BLE001 — never crash core lab due to email failure
        return NotificationResult(
            sent=False,
            status="failed",
            kind=kind,
            reason=redact_secrets(f"Email delivery error: {type(exc).__name__}: {exc}"),
            dedup_hash=dedup_hash,
        )

    _record_sent_hash(dedup_hash, kind, path=log_path)
    return NotificationResult(
        sent=True,
        status="sent",
        kind=kind,
        reason="Notification delivered via SMTP SSL.",
        dedup_hash=dedup_hash,
    )


def notify_daily_run(
    record: dict[str, Any] | None,
    *,
    pr_url: str | None = None,
    report_url: str | None = None,
    email_config: EmailConfig | None = None,
    log_path: Path = NOTIFICATION_LOG_PATH,
    smtp_factory: Any = None,
) -> NotificationResult:
    """Send daily execution summary or immediate failure alert."""
    if record is None or record.get("status") == "skipped":
        return NotificationResult(
            sent=False,
            status="noop_skipped",
            kind="daily",
            reason="No engineering task was executed; success email suppressed.",
        )

    status = str(record.get("status", "unknown"))
    is_failure = status != "completed"
    kind = "failure" if is_failure else "daily"
    task_id = str(record.get("task_id", "unknown"))
    title = str(record.get("task_title", task_id))
    run_id = str(record.get("run_id", task_id))
    duration_s = float(record.get("duration_ms", 0.0)) / 1000.0
    tests_str = f"{record.get('tests_passed', 0)} passed / {record.get('tests_failed', 0)} failed / {record.get('tests_skipped', 0)} skipped"

    bench = record.get("benchmark_summary")
    bench_str = "Not applicable"
    if bench and bench.get("measurements"):
        fastest = min(bench["measurements"], key=lambda m: float(m["mean_ms"]))
        bench_str = f"{bench.get('id')} — fastest: {fastest['implementation']} ({fastest['mean_ms']:.3f} ms)"

    rows: list[tuple[str, str]] = [
        ("Status", status.upper()),
        ("Experiment", f"{task_id} — {title}"),
        ("Test Results", tests_str),
        ("Benchmark", bench_str),
        ("Duration", f"{duration_s:.2f} s"),
        ("Run ID", run_id),
    ]
    if is_failure and record.get("error_message"):
        rows.append(("Failure Detail", str(record["error_message"])[:400]))
    if report_url or record.get("report_md_path"):
        rows.append(("Report", report_url or str(record.get("report_md_path"))))
    if pr_url or record.get("pr_url"):
        rows.append(("Pull Request", pr_url or str(record.get("pr_url"))))

    subject = (
        f"[Python Lab] FAILURE — {task_id}: {title}"
        if is_failure
        else f"[Python Lab] Daily Run Completed — {task_id}: {title}"
    )
    return send_notification(
        kind=kind,
        subject=subject,
        rows=rows,
        dedup_key=f"{run_id}:{status}",
        email_config=email_config,
        log_path=log_path,
        smtp_factory=smtp_factory,
    )


def notify_pipeline_failure(
    stage: str,
    detail: str,
    *,
    dedup_key: str | None = None,
    email_config: EmailConfig | None = None,
    log_path: Path = NOTIFICATION_LOG_PATH,
    smtp_factory: Any = None,
) -> NotificationResult:
    """Immediately report workflow, dependency, report, or GitHub publishing failures."""
    today = datetime.now(UTC).strftime("%Y-%m-%d")
    key = dedup_key or f"{stage}:{today}"
    return send_notification(
        kind="failure",
        subject=f"[Python Lab] Pipeline Failure — {stage}",
        rows=[
            ("Stage", stage),
            ("Date (UTC)", datetime.now(UTC).isoformat()),
            ("Detail", detail[:600]),
        ],
        dedup_key=key,
        email_config=email_config,
        log_path=log_path,
        smtp_factory=smtp_factory,
    )


def notify_weekly_summary(
    weekly_report: dict[str, Any],
    *,
    pr_url: str | None = None,
    email_config: EmailConfig | None = None,
    log_path: Path = NOTIFICATION_LOG_PATH,
    smtp_factory: Any = None,
) -> NotificationResult:
    """Send consolidated weekly engineering summary email."""
    week_key = str(weekly_report.get("week_key", datetime.now(UTC).strftime("%Y-W%V")))
    rows: list[tuple[str, str]] = [
        ("Week", week_key),
        ("Completed Runs", str(weekly_report.get("completed_runs", 0))),
        ("Failed Runs", str(weekly_report.get("failed_runs", 0))),
        (
            "Tests Summary",
            f"{weekly_report.get('tests_passed', 0)} passed / {weekly_report.get('tests_failed', 0)} failed",
        ),
        (
            "Registry Progress",
            f"{weekly_report.get('registry_completed', 0)} / {weekly_report.get('registry_total', 0)} completed ({weekly_report.get('registry_pending', 0)} pending)",
        ),
        (
            "Benchmarks Recorded",
            str(len(weekly_report.get("benchmarks", []))),
        ),
    ]
    if pr_url:
        rows.append(("Review Pull Request", pr_url))
    return send_notification(
        kind="weekly",
        subject=f"[Python Lab] Weekly Summary — {week_key}",
        rows=rows,
        dedup_key=week_key,
        email_config=email_config,
        log_path=log_path,
        smtp_factory=smtp_factory,
    )
