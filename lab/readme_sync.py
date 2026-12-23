"""Safely sync verified lab metrics and live SVG telemetry in README.md."""

from __future__ import annotations

import html
from datetime import UTC, datetime
from pathlib import Path

from lab.config import (
    HISTORY_PATH,
    README_PATH,
    REGISTRY_PATH,
    REPO_ROOT,
    atomic_write_text,
)
from lab.history import load_history, summarize_history
from lab.models import CATEGORY_LABELS, VALID_CATEGORIES, TaskSpec
from lab.registry import load_registry

START_MARKER = "<!-- LAB_STATUS_START -->"
END_MARKER = "<!-- LAB_STATUS_END -->"
TELEMETRY_SVG_PATH: Path = REPO_ROOT / "docs" / "assets" / "telemetry.svg"


def render_telemetry_svg(tasks: list[TaskSpec], summary: dict[str, object]) -> str:
    """Render a bold, high-contrast animated SVG telemetry card from real data."""
    total = len(tasks)
    completed = sum(1 for t in tasks if t.status == "completed")
    pending = sum(1 for t in tasks if t.status == "pending")
    failed = sum(1 for t in tasks if t.status == "failed")
    pct = round((completed / total) * 100, 1) if total else 0.0
    bar_width = max(12.0, round((completed / max(1, total)) * 1104.0, 1))
    updated = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    success_rate = summary.get("success_rate_pct", 0.0)
    tests_passed = summary.get("total_tests_passed", 0)
    total_runs = summary.get("total_runs", 0)

    bar_palette = ("#38BDF8", "#FFD60A", "#FF3B30", "#FFFFFF")
    domain_blocks: list[str] = []
    col_width = 356
    row_height = 42
    for idx, cat in enumerate(VALID_CATEGORIES):
        col = idx % 3
        row = idx // 3
        x = 44 + col * (col_width + 18)
        y = 186 + row * row_height
        cat_tasks = [t for t in tasks if t.category == cat]
        c_done = sum(1 for t in cat_tasks if t.status == "completed")
        c_tot = len(cat_tasks)
        fill_w = max(6.0, round((c_done / max(1, c_tot)) * (col_width - 16), 1)) if c_done > 0 else 0.0
        accent = bar_palette[idx % len(bar_palette)]
        label = html.escape(CATEGORY_LABELS[cat])
        domain_blocks.append(
            f'<g transform="translate({x}, {y})">'
            f'<text x="0" y="12" fill="#FFFFFF" font-family="-apple-system,Segoe UI,sans-serif" font-size="12" font-weight="700">{label}</text>'
            f'<text x="{col_width - 16}" y="12" text-anchor="end" fill="{accent}" font-family="ui-monospace,Consolas,monospace" font-size="11.5" font-weight="800">{c_done}/{c_tot}</text>'
            f'<rect x="0" y="20" width="{col_width - 16}" height="7" rx="3.5" fill="#1E293B"/>'
            f'<rect x="0" y="20" width="{fill_w}" height="7" rx="3.5" fill="{accent}">'
            f'<animate attributeName="width" from="0" to="{fill_w}" dur="1.1s" fill="freeze"/>'
            f"</rect>"
            f"</g>"
        )

    cards = [
        ("TOTAL EXPERIMENTS", str(total), "#FFFFFF", "#38BDF8", f"{len(VALID_CATEGORIES)} domains"),
        ("COMPLETED", str(completed), "#38BDF8", "#38BDF8", f"{pct}% complete"),
        ("PENDING QUEUE", str(pending), "#FFD60A", "#FFD60A", "1 task / day"),
        ("SUCCESS RATE", f"{success_rate}%", "#FFFFFF", "#FF3B30", f"{total_runs} runs recorded"),
        ("TESTS PASSED", str(tests_passed), "#FF3B30" if failed else "#38BDF8", "#FFFFFF", f"{failed} failed tasks"),
    ]
    card_svgs: list[str] = []
    card_w = 210
    gap = 13
    for idx, (lbl, val, val_color, stripe_color, sub) in enumerate(cards):
        cx = 44 + idx * (card_w + gap)
        card_svgs.append(
            f'<g transform="translate({cx}, 64)">'
            f'<rect width="{card_w}" height="78" rx="8" fill="#0F172A" stroke="#FFFFFF" stroke-width="1.5"/>'
            f'<rect x="0" y="0" width="{card_w}" height="5" rx="2.5" fill="{stripe_color}"/>'
            f'<text x="14" y="24" fill="#CBD5E1" font-family="ui-monospace,Consolas,monospace" font-size="10" font-weight="800" letter-spacing="1">{lbl}</text>'
            f'<text x="14" y="53" fill="{val_color}" font-family="ui-monospace,Consolas,monospace" font-size="24" font-weight="900">{html.escape(val)}</text>'
            f'<text x="14" y="70" fill="#94A3B8" font-family="-apple-system,Segoe UI,sans-serif" font-size="11" font-weight="600">{html.escape(sub)}</text>'
            f"</g>"
        )

    return "\n".join(
        [
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1192 372" width="1192" height="372" role="img" aria-label="Live Lab Telemetry Board">',
            "  <defs>",
            '    <linearGradient id="progressBarGrad" x1="0%" y1="0%" x2="100%" y2="0%">',
            '      <stop offset="0%" stop-color="#FF3B30"/>',
            '      <stop offset="50%" stop-color="#FFD60A"/>',
            '      <stop offset="100%" stop-color="#38BDF8"/>',
            "    </linearGradient>",
            "  </defs>",
            '  <rect x="4" y="4" width="1184" height="364" rx="14" fill="#38BDF8"/>',
            '  <rect width="1184" height="364" rx="14" fill="#090D16" stroke="#FFFFFF" stroke-width="2.5"/>',
            '  <circle cx="52" cy="34" r="5" fill="#FF3B30">',
            '    <animate attributeName="opacity" values="1;0.25;1" dur="1.5s" repeatCount="indefinite"/>',
            "  </circle>",
            '  <text x="68" y="39" fill="#FFFFFF" font-family="ui-monospace,Consolas,monospace" font-size="13" font-weight="900" letter-spacing="1.2">LIVE LAB TELEMETRY <tspan fill="#FFD60A">::</tspan> <tspan fill="#38BDF8">REAL EXECUTIONS</tspan></text>',
            f'  <text x="1144" y="39" text-anchor="end" fill="#FFD60A" font-family="ui-monospace,Consolas,monospace" font-size="11.5" font-weight="800">SYNCED {html.escape(updated)}</text>',
            *card_svgs,
            '  <rect x="44" y="156" width="1104" height="10" rx="5" fill="#1E293B" stroke="#334155" stroke-width="1"/>',
            f'  <rect x="44" y="156" width="{bar_width}" height="10" rx="5" fill="url(#progressBarGrad)">',
            f'    <animate attributeName="width" from="0" to="{bar_width}" dur="1.2s" fill="freeze"/>',
            "  </rect>",
            *domain_blocks,
            "</svg>",
            "",
        ]
    )


def render_readme_status_block(
    registry_path: Path = REGISTRY_PATH,
    history_path: Path = HISTORY_PATH,
) -> str:
    _, tasks = load_registry(registry_path)
    records = load_history(history_path)
    summary = summarize_history(records)

    completed = sum(1 for t in tasks if t.status == "completed")
    pending = sum(1 for t in tasks if t.status == "pending")
    failed = sum(1 for t in tasks if t.status == "failed")
    updated_date = datetime.now(UTC).strftime("%Y-%m-%d")

    return "\n".join(
        [
            START_MARKER,
            "| Metric | Measured Value |",
            "| --- | ---: |",
            f"| Total Registered Experiments | {len(tasks)} |",
            f"| Registry Completed | {completed} |",
            f"| Registry Pending | {pending} |",
            f"| Registry Failed | {failed} |",
            f"| Recorded Executions | {summary['total_runs']} |",
            f"| Successful Runs | {summary['successful_runs']} |",
            f"| Failed Runs | {summary['failed_runs']} |",
            f"| Tests Passed (Executed Runs) | {summary['total_tests_passed']} |",
            f"| Last Synced (UTC) | `{updated_date}` |",
            END_MARKER,
        ]
    )


def sync_readme(
    readme_path: Path = README_PATH,
    registry_path: Path = REGISTRY_PATH,
    history_path: Path = HISTORY_PATH,
    telemetry_svg_path: Path = TELEMETRY_SVG_PATH,
) -> bool:
    """Update README status block and live telemetry SVG when content changed."""
    _, tasks = load_registry(registry_path)
    records = load_history(history_path)
    summary = summarize_history(records)

    svg_changed = False
    if readme_path == README_PATH:
        svg_content = render_telemetry_svg(tasks, summary)
        existing_svg = (
            telemetry_svg_path.read_text(encoding="utf-8") if telemetry_svg_path.exists() else ""
        )
        if svg_content != existing_svg:
            atomic_write_text(telemetry_svg_path, svg_content)
            svg_changed = True

    if not readme_path.exists():
        return svg_changed
    original = readme_path.read_text(encoding="utf-8")
    if START_MARKER not in original or END_MARKER not in original:
        return svg_changed
    before, remainder = original.split(START_MARKER, 1)
    _, after = remainder.split(END_MARKER, 1)
    replacement = render_readme_status_block(registry_path=registry_path, history_path=history_path)
    updated = f"{before}{replacement}{after}"
    if updated == original:
        return svg_changed
    atomic_write_text(readme_path, updated)
    return True
