"""Safe configuration loading and secret redaction for Python Engineering Lab."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REPO_ROOT: Path = Path(__file__).resolve().parent.parent
CONFIG_DIR: Path = REPO_ROOT / "config"
LAB_CONFIG_PATH: Path = CONFIG_DIR / "lab_config.json"
REGISTRY_PATH: Path = CONFIG_DIR / "task_registry.yaml"
REPORTS_DIR: Path = REPO_ROOT / "reports"
DAILY_REPORTS_DIR: Path = REPORTS_DIR / "daily"
WEEKLY_REPORTS_DIR: Path = REPORTS_DIR / "weekly"
BENCHMARK_REPORTS_DIR: Path = REPORTS_DIR / "benchmarks"
DATA_DIR: Path = REPO_ROOT / "data"
HISTORY_PATH: Path = DATA_DIR / "history" / "executions.json"
NOTIFICATION_LOG_PATH: Path = DATA_DIR / "history" / "notification_log.json"
FIXTURES_DIR: Path = DATA_DIR / "fixtures"
WEB_PUBLIC_DATA_DIR: Path = REPO_ROOT / "web" / "public" / "data"
WEB_PUBLIC_CHARTS_DIR: Path = REPO_ROOT / "web" / "public" / "charts"
README_PATH: Path = REPO_ROOT / "README.md"

SECRET_ENV_KEYS: tuple[str, ...] = (
    "LAB_EMAIL_ADDRESS",
    "LAB_EMAIL_APP_PASSWORD",
    "LAB_NOTIFICATION_RECIPIENT",
    "GITHUB_TOKEN",
    "GH_TOKEN",
)


@dataclass(frozen=True)
class EmailConfig:
    """Runtime email settings loaded solely from environment variables."""

    sender: str
    app_password: str
    recipient: str
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 465

    @property
    def is_configured(self) -> bool:
        return bool(self.sender and self.app_password and self.recipient)

    def missing_keys(self) -> list[str]:
        missing: list[str] = []
        if not self.sender:
            missing.append("LAB_EMAIL_ADDRESS")
        if not self.app_password:
            missing.append("LAB_EMAIL_APP_PASSWORD")
        if not self.recipient:
            missing.append("LAB_NOTIFICATION_RECIPIENT")
        return missing


@dataclass(frozen=True)
class GitHubConfig:
    """Runtime GitHub API settings loaded solely from environment variables."""

    token: str
    repository: str
    bot_name: str
    bot_email: str

    @property
    def is_configured(self) -> bool:
        return bool(self.token and self.repository and "/" in self.repository)


def load_lab_config(path: Path = LAB_CONFIG_PATH) -> dict[str, Any]:
    """Load the static non-secret lab configuration JSON."""
    if not path.exists():
        raise FileNotFoundError(f"Lab configuration missing at {path}")
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return data


def load_email_config() -> EmailConfig:
    """Read Gmail SMTP configuration from environment variables only."""
    port_raw = os.environ.get("LAB_SMTP_PORT", "465").strip()
    try:
        smtp_port = int(port_raw)
    except ValueError:
        smtp_port = 465
    return EmailConfig(
        sender=os.environ.get("LAB_EMAIL_ADDRESS", "").strip(),
        app_password=os.environ.get("LAB_EMAIL_APP_PASSWORD", "").strip(),
        recipient=os.environ.get("LAB_NOTIFICATION_RECIPIENT", "").strip(),
        smtp_host=os.environ.get("LAB_SMTP_HOST", "smtp.gmail.com").strip() or "smtp.gmail.com",
        smtp_port=smtp_port,
    )


def load_github_config() -> GitHubConfig:
    """Read GitHub integration settings from environment variables."""
    lab_cfg = load_lab_config()
    identity = lab_cfg.get("automation_identity", {})
    token = (
        os.environ.get("GITHUB_TOKEN", "").strip()
        or os.environ.get("GH_TOKEN", "").strip()
    )
    return GitHubConfig(
        token=token,
        repository=os.environ.get("GITHUB_REPOSITORY", "").strip(),
        bot_name=os.environ.get(
            "LAB_GIT_BOT_NAME",
            str(identity.get("git_name", "python-engineering-lab-bot")),
        ).strip(),
        bot_email=os.environ.get(
            "LAB_GIT_BOT_EMAIL",
            str(
                identity.get(
                    "git_email",
                    "python-engineering-lab-bot@users.noreply.github.com",
                )
            ),
        ).strip(),
    )


def redact_secrets(text: str) -> str:
    """Scrub any active secret environment values from logs or reports."""
    sanitized = text
    for key in SECRET_ENV_KEYS:
        value = os.environ.get(key, "").strip()
        if value and len(value) >= 4:
            sanitized = sanitized.replace(value, f"[REDACTED:{key}]")
    return sanitized


def safe_resolve_path(relative_path: str, base_dir: Path = REPO_ROOT) -> Path:
    """Resolve a repository-relative path and block directory traversal."""
    if not relative_path or "\x00" in relative_path:
        raise ValueError(f"Invalid path value: {relative_path!r}")
    candidate = (base_dir / relative_path).resolve()
    root_resolved = base_dir.resolve()
    if candidate != root_resolved and root_resolved not in candidate.parents:
        raise ValueError(f"Path escapes repository root: {relative_path!r}")
    return candidate


def atomic_write_text(path: Path, content: str, encoding: str = "utf-8") -> None:
    """Write text atomically to avoid truncated JSON/YAML/Markdown state files."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_text(content, encoding=encoding)
    os.replace(tmp_path, path)


def atomic_write_json(path: Path, payload: Any) -> None:
    """Serialize formatted JSON atomically with trailing newline."""
    atomic_write_text(path, json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
