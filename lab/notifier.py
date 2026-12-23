"""Gmail SMTP notification engine with colorful mobile-ready HTML, CID logos, and dedup."""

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
    BENCHMARK_REPORTS_DIR,
    NOTIFICATION_LOG_PATH,
    REPO_ROOT,
    EmailConfig,
    atomic_write_json,
    load_email_config,
    redact_secrets,
)
from lab.models import NotificationResult

DEFAULT_DASHBOARD_URL = "https://python-engineering-lab.netlify.app/"
LAB_LOGO_PNG = REPO_ROOT / "docs" / "assets" / "logo.png"
GITHUB_MARK_PNG = REPO_ROOT / "docs" / "assets" / "github-mark.png"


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


def _theme_for_kind(kind: str) -> tuple[str, str, str, str]:
    """Return (badge_label, badge_bg, badge_fg, accent_color) per notification kind."""
    if kind == "failure":
        return ("ACTION NEEDED · FAILED", "#FEE2E2", "#B91C1C", "#FF3B30")
    if kind == "weekly":
        return ("WEEKLY LAB DIGEST", "#E0F2FE", "#0369A1", "#38BDF8")
    return ("DAILY RUN · VERIFIED", "#DCFCE7", "#15803D", "#22C55E")


def _wrap_html(
    title: str,
    body_rows: list[tuple[str, str]],
    footer_note: str,
    *,
    kind: str = "daily",
    summary_text: str = "",
    highlights: list[tuple[str, str, str]] | None = None,
    pr_url: str | None = None,
    report_url: str | None = None,
    dashboard_url: str = DEFAULT_DASHBOARD_URL,
    has_lab_logo: bool = False,
    has_github_mark: bool = False,
    has_chart: bool = False,
) -> str:
    badge_label, badge_bg, badge_fg, accent_color = _theme_for_kind(kind)

    logo_block = (
        "<img src='cid:lab-logo' width='48' height='48' alt='Python Engineering Lab' "
        "style='display:block;border-radius:10px;border:2px solid #FFFFFF;'/>"
        if has_lab_logo
        else "<div style='width:44px;height:44px;border-radius:10px;background:#38BDF8;color:#090D16;"
        "font-family:Consolas,monospace;font-weight:900;font-size:15px;line-height:44px;text-align:center;'>PY</div>"
    )
    gh_badge = (
        "<table cellpadding='0' cellspacing='0' border='0'><tr>"
        "<td style='vertical-align:middle;padding-right:6px;'>"
        "<img src='cid:github-mark' width='22' height='22' alt='GitHub' style='display:block;border-radius:50%;'/>"
        "</td>"
        "<td style='vertical-align:middle;font-family:Consolas,monospace;font-size:11px;font-weight:700;color:#E2E8F0;'>"
        "GitHub Actions</td></tr></table>"
        if has_github_mark
        else "<span style='font-family:Consolas,monospace;font-size:11px;font-weight:700;color:#38BDF8;'>GitHub Actions</span>"
    )

    highlights_html = ""
    if highlights:
        cells = []
        for h_label, h_value, h_color in highlights:
            cells.append(
                "<td style='width:33.3%;padding:10px 8px;background:#F8FAFC;border:1px solid #E2E8F0;vertical-align:top;'>"
                f"<div style='font-family:Consolas,monospace;font-size:10px;font-weight:700;text-transform:uppercase;letter-spacing:0.06em;color:#64748B;'>{html.escape(h_label)}</div>"
                f"<div style='margin-top:4px;font-family:Consolas,monospace;font-size:15px;font-weight:800;color:{h_color};'>{html.escape(h_value)}</div>"
                "</td>"
            )
        highlights_html = (
            "<div style='padding:0 20px 14px;'>"
            "<table style='width:100%;border-collapse:separate;border-spacing:6px 0;'><tr>"
            + "".join(cells)
            + "</tr></table></div>"
        )

    rows_html = ""
    for idx, (k, v) in enumerate(body_rows):
        row_bg = "#FFFFFF" if idx % 2 == 0 else "#F8FAFC"
        val_html = html.escape(v)
        if v.startswith("http://") or v.startswith("https://"):
            escaped_url = html.escape(v, quote=True)
            val_html = f"<a href='{escaped_url}' style='color:#0284C7;text-decoration:none;font-weight:600;word-break:break-all;'>{escaped_url}</a>"
        rows_html += (
            f"<tr style='background:{row_bg};'>"
            f"<td style='padding:10px 14px;border-bottom:1px solid #E2E8F0;color:#475569;font-size:12.5px;font-weight:600;width:34%;vertical-align:top;'>{html.escape(k)}</td>"
            f"<td style='padding:10px 14px;border-bottom:1px solid #E2E8F0;color:#0F172A;font-size:12.5px;font-family:Consolas,monospace;word-break:break-word;'>{val_html}</td>"
            "</tr>"
        )

    chart_block = ""
    if has_chart:
        chart_block = (
            "<div style='padding:8px 20px 16px;'>"
            "<div style='border:1px solid #CBD5E1;border-radius:10px;overflow:hidden;background:#FFFFFF;'>"
            "<div style='padding:8px 12px;background:#0F172A;color:#FFD60A;font-family:Consolas,monospace;font-size:11px;font-weight:700;letter-spacing:0.06em;'>"
            "BENCHMARK PERFORMANCE CHART (MEASURED)</div>"
            "<img src='cid:bench-chart' alt='Benchmark Performance Chart' style='display:block;width:100%;height:auto;'/>"
            "</div></div>"
        )

    buttons: list[str] = []
    if pr_url:
        safe_pr = html.escape(pr_url, quote=True)
        buttons.append(
            f"<a href='{safe_pr}' style='display:inline-block;margin:4px 6px 4px 0;padding:10px 16px;border-radius:8px;"
            "background:#0F172A;color:#FFFFFF;font-family:-apple-system,Segoe UI,sans-serif;font-size:13px;font-weight:700;"
            "text-decoration:none;border:2px solid #38BDF8;'>Review PR on GitHub &rarr;</a>"
        )
    if dashboard_url:
        safe_dash = html.escape(dashboard_url, quote=True)
        buttons.append(
            f"<a href='{safe_dash}' style='display:inline-block;margin:4px 6px 4px 0;padding:10px 16px;border-radius:8px;"
            "background:#15803D;color:#FFFFFF;font-family:-apple-system,Segoe UI,sans-serif;font-size:13px;font-weight:700;"
            "text-decoration:none;'>Open Live Dashboard &rarr;</a>"
        )
    if report_url:
        safe_rep = html.escape(report_url, quote=True)
        buttons.append(
            f"<a href='{safe_rep}' style='display:inline-block;margin:4px 0;padding:10px 16px;border-radius:8px;"
            "background:#FFD60A;color:#090D16;font-family:-apple-system,Segoe UI,sans-serif;font-size:13px;font-weight:800;"
            "text-decoration:none;'>Read Full Report</a>"
        )
    buttons_html = (
        f"<div style='padding:6px 20px 20px;'>{''.join(buttons)}</div>" if buttons else ""
    )

    summary_block = (
        f"<p style='margin:0 0 12px;font-size:13.5px;line-height:1.55;color:#334155;'>{html.escape(summary_text)}</p>"
        if summary_text
        else ""
    )

    return (
        "<!doctype html><html><head><meta name='viewport' content='width=device-width,initial-scale=1.0'/>"
        "<meta name='color-scheme' content='light'/><meta name='supported-color-schemes' content='light'/></head>"
        "<body style='margin:0;padding:16px;background:#EFF2F6;font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif;color:#0F172A;'>"
        "<div style='max-width:640px;margin:0 auto;background:#FFFFFF;border-radius:14px;overflow:hidden;border:2px solid #0F172A;'>"
        # Quad-color top strip: Red, Yellow, White, Sky Blue
        "<table style='width:100%;border-collapse:collapse;'><tr>"
        "<td style='width:25%;height:6px;background:#FF3B30;'></td>"
        "<td style='width:25%;height:6px;background:#FFD60A;'></td>"
        "<td style='width:25%;height:6px;background:#FFFFFF;'></td>"
        "<td style='width:25%;height:6px;background:#38BDF8;'></td>"
        "</tr></table>"
        # Obsidian Header with Project Logo + GitHub Mark
        "<div style='padding:18px 20px;background:#090D16;color:#FFFFFF;'>"
        "<table style='width:100%;border-collapse:collapse;'><tr>"
        f"<td style='width:58px;vertical-align:middle;'>{logo_block}</td>"
        "<td style='vertical-align:middle;'>"
        "<div style='font-family:Consolas,monospace;font-size:11px;font-weight:800;letter-spacing:0.1em;color:#FFD60A;text-transform:uppercase;'>Python Engineering Lab</div>"
        "<div style='font-size:12px;color:#94A3B8;margin-top:2px;'>Autonomous Daily Experiment &amp; CI Telemetry</div>"
        "</td>"
        f"<td style='text-align:right;vertical-align:top;'>{gh_badge}</td>"
        "</tr></table>"
        f"<div style='margin-top:14px;display:inline-block;padding:4px 10px;border-radius:999px;background:{badge_bg};color:{badge_fg};font-family:Consolas,monospace;font-size:11px;font-weight:800;letter-spacing:0.06em;'>"
        f"{html.escape(badge_label)}</div>"
        f"<h1 style='margin:10px 0 0;font-size:19px;font-weight:800;line-height:1.3;color:#FFFFFF;'>{html.escape(title)}</h1>"
        "</div>"
        # Plain-English Summary + Highlight Cards
        f"<div style='padding:18px 20px 6px;border-top:4px solid {accent_color};'>{summary_block}</div>"
        f"{highlights_html}"
        # Data Rows Table
        "<div style='padding:0 20px 14px;'>"
        "<table style='width:100%;border-collapse:collapse;border:1px solid #CBD5E1;border-radius:8px;overflow:hidden;'>"
        f"{rows_html}</table></div>"
        # Optional Benchmark Chart & Action Buttons
        f"{chart_block}"
        f"{buttons_html}"
        # Footer
        "<div style='padding:14px 20px;background:#0F172A;color:#CBD5E1;font-size:11.5px;line-height:1.45;'>"
        f"{html.escape(footer_note)}<br/>"
        "<span style='color:#38BDF8;font-family:Consolas,monospace;'>Scheduled Mon-Sun at 09:17 IST · Netlify + GitHub Actions</span>"
        "</div>"
        "</div></body></html>"
    )


def _attach_cid_png(html_part: Any, image_path: Path, cid: str) -> bool:
    if not image_path.is_file():
        return False
    try:
        data = image_path.read_bytes()
        html_part.add_related(data, maintype="image", subtype="png", cid=f"<{cid}>", filename=image_path.name)
        return True
    except OSError:
        return False


def send_notification(
    *,
    kind: str,
    subject: str,
    rows: list[tuple[str, str]],
    dedup_key: str,
    footer_note: str = "Automated notification from Python Engineering Lab.",
    summary_text: str = "",
    highlights: list[tuple[str, str, str]] | None = None,
    pr_url: str | None = None,
    report_url: str | None = None,
    chart_path: Path | None = None,
    email_config: EmailConfig | None = None,
    log_path: Path = NOTIFICATION_LOG_PATH,
    smtp_factory: Any = None,
) -> NotificationResult:
    """Deliver a deduplicated plain-text + colorful HTML email via Gmail SMTP SSL.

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
    if summary_text:
        plain_lines.extend([redact_secrets(summary_text), ""])
    for label, value in rows:
        plain_lines.append(f"{label}: {redact_secrets(value)}")
    plain_lines.extend(["", f"Dashboard: {DEFAULT_DASHBOARD_URL}", footer_note])
    msg.set_content("\n".join(plain_lines))

    has_lab_logo = LAB_LOGO_PNG.is_file()
    has_github_mark = GITHUB_MARK_PNG.is_file()
    has_chart = bool(chart_path and chart_path.is_file())

    html_body = _wrap_html(
        redact_secrets(subject),
        [(k, redact_secrets(v)) for k, v in rows],
        footer_note,
        kind=kind,
        summary_text=redact_secrets(summary_text),
        highlights=highlights,
        pr_url=redact_secrets(pr_url) if pr_url else None,
        report_url=redact_secrets(report_url) if report_url else None,
        has_lab_logo=has_lab_logo,
        has_github_mark=has_github_mark,
        has_chart=has_chart,
    )
    msg.add_alternative(html_body, subtype="html")
    payload = msg.get_payload()
    if isinstance(payload, list) and len(payload) > 1:
        html_part = payload[1]
        if has_lab_logo:
            _attach_cid_png(html_part, LAB_LOGO_PNG, "lab-logo")
        if has_github_mark:
            _attach_cid_png(html_part, GITHUB_MARK_PNG, "github-mark")
        if has_chart and chart_path is not None:
            _attach_cid_png(html_part, chart_path, "bench-chart")

    try:
        client_factory = smtp_factory or smtplib.SMTP_SSL
        with client_factory(cfg.smtp_host, cfg.smtp_port, timeout=20) as smtp:
            smtp.login(cfg.sender, cfg.app_password)
            smtp.send_message(msg)
    except Exception as exc:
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
    passed = int(record.get("tests_passed", 0))
    failed = int(record.get("tests_failed", 0))
    skipped = int(record.get("tests_skipped", 0))
    tests_str = f"{passed} passed / {failed} failed / {skipped} skipped"

    bench = record.get("benchmark_summary")
    bench_str = "Not required for this task"
    bench_highlight = "No benchmark"
    chart_path: Path | None = None
    if bench and bench.get("measurements"):
        fastest = min(bench["measurements"], key=lambda m: float(m["mean_ms"]))
        bench_id = str(bench.get("id", ""))
        bench_str = f"{bench_id} — fastest: {fastest['implementation']} ({fastest['mean_ms']:.3f} ms)"
        bench_highlight = f"{fastest['mean_ms']:.3f} ms"
        candidate_chart = BENCHMARK_REPORTS_DIR / f"{bench_id}.png"
        if candidate_chart.is_file():
            chart_path = candidate_chart

    resolved_pr = pr_url or (str(record["pr_url"]) if record.get("pr_url") else None)
    resolved_report = report_url or (str(record["report_md_path"]) if record.get("report_md_path") else None)

    summary_text = (
        f"Automated execution failed on {task_id} ({title}). Review the failure detail below."
        if is_failure
        else f"Today's scheduled Python module ({task_id}: {title}) ran cleanly, passed {passed} unit test(s), and saved updated telemetry."
    )
    highlights = [
        ("Tests Passed", f"{passed}/{passed + failed}", "#DC2626" if failed else "#15803D"),
        ("Run Time", f"{duration_s:.2f} s", "#0284C7"),
        ("Fastest Speed", bench_highlight, "#B45309"),
    ]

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
    if resolved_report:
        rows.append(("Report", resolved_report))
    if resolved_pr:
        rows.append(("Pull Request", resolved_pr))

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
        summary_text=summary_text,
        highlights=highlights,
        pr_url=resolved_pr,
        report_url=resolved_report if resolved_report and resolved_report.startswith("http") else None,
        chart_path=chart_path,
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
        summary_text=f"GitHub Actions encountered an issue during the '{stage}' stage. Please inspect the detail below.",
        highlights=[
            ("Stage", stage[:18], "#DC2626"),
            ("Status", "FAILED", "#FF3B30"),
            ("Date UTC", today, "#0F172A"),
        ],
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
    completed_runs = int(weekly_report.get("completed_runs", 0))
    failed_runs = int(weekly_report.get("failed_runs", 0))
    tests_passed = int(weekly_report.get("tests_passed", 0))
    tests_failed = int(weekly_report.get("tests_failed", 0))
    reg_done = int(weekly_report.get("registry_completed", 0))
    reg_tot = int(weekly_report.get("registry_total", 0))

    rows: list[tuple[str, str]] = [
        ("Week", week_key),
        ("Completed Runs", str(completed_runs)),
        ("Failed Runs", str(failed_runs)),
        ("Tests Summary", f"{tests_passed} passed / {tests_failed} failed"),
        (
            "Registry Progress",
            f"{reg_done} / {reg_tot} completed ({weekly_report.get('registry_pending', 0)} pending)",
        ),
        ("Benchmarks Recorded", str(len(weekly_report.get("benchmarks", [])))),
    ]
    if pr_url:
        rows.append(("Review Pull Request", pr_url))
    return send_notification(
        kind="weekly",
        subject=f"[Python Lab] Weekly Summary — {week_key}",
        summary_text=f"Weekly engineering digest for {week_key}: {completed_runs} verified runs and {reg_done}/{reg_tot} total experiments completed.",
        highlights=[
            ("Weekly Runs", str(completed_runs), "#0284C7"),
            ("Tests Passed", str(tests_passed), "#15803D"),
            ("Registry Done", f"{reg_done}/{reg_tot}", "#B45309"),
        ],
        rows=rows,
        dedup_key=week_key,
        pr_url=pr_url,
        email_config=email_config,
        log_path=log_path,
        smtp_factory=smtp_factory,
    )
