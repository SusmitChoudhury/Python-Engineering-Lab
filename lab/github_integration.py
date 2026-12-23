"""GitHub REST API client with rate-limit handling, change detection, and PR deduplication."""

from __future__ import annotations

import subprocess
import time
from typing import Any

import requests

from lab.config import REPO_ROOT, GitHubConfig, load_github_config, redact_secrets

GITHUB_API_BASE = "https://api.github.com"


class GitHubAPIError(RuntimeError):
    """Raised when a GitHub API request fails after safe handling."""


def detect_meaningful_changes(repo_root=REPO_ROOT) -> list[str]:
    """Return list of modified/untracked files via git status --porcelain."""
    proc = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        shell=False,
        check=False,
    )
    if proc.returncode != 0:
        return []
    files: list[str] = []
    for line in proc.stdout.splitlines():
        if len(line) >= 4:
            files.append(line[3:].strip())
    return files


class GitHubClient:
    """Minimal, secure GitHub REST API wrapper with rate-limit awareness."""

    def __init__(self, config: GitHubConfig | None = None, session: requests.Session | None = None) -> None:
        self.config = config or load_github_config()
        self.session = session or requests.Session()
        self.session.headers.update(
            {
                "Accept": "application/vnd.github+json",
                "User-Agent": "Python-Engineering-Lab/1.0",
                "X-GitHub-Api-Version": "2022-11-28",
            }
        )
        if self.config.token:
            self.session.headers["Authorization"] = f"Bearer {self.config.token}"

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        if not self.config.is_configured:
            raise GitHubAPIError("GitHub token or GITHUB_REPOSITORY is not configured.")
        url = f"{GITHUB_API_BASE}{path}"
        last_error: str | None = None
        for attempt in range(3):
            try:
                resp = self.session.request(method, url, timeout=20, **kwargs)
            except requests.RequestException as exc:
                last_error = redact_secrets(str(exc))
                if attempt < 2:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                raise GitHubAPIError(f"GitHub network error: {last_error}") from exc

            remaining = resp.headers.get("X-RateLimit-Remaining")
            if resp.status_code == 403 and remaining == "0":
                reset_ts = resp.headers.get("X-RateLimit-Reset", "unknown")
                raise GitHubAPIError(
                    f"GitHub API rate limit exhausted (resets at epoch {reset_ts})."
                )
            if resp.status_code in {429, 502, 503} and attempt < 2:
                time.sleep(2.0 * (attempt + 1))
                continue
            if resp.status_code >= 400:
                detail = redact_secrets(resp.text[:300])
                raise GitHubAPIError(f"GitHub API {resp.status_code} on {method} {path}: {detail}")
            if resp.status_code == 204 or not resp.text:
                return None
            return resp.json()
        raise GitHubAPIError(f"GitHub API failed: {last_error or 'unknown error'}")

    def list_open_pull_requests(self, head_branch: str | None = None) -> list[dict[str, Any]]:
        """List open pull requests, optionally filtered by head branch name."""
        params: dict[str, str] = {"state": "open", "per_page": "50"}
        if head_branch and "/" in self.config.repository:
            owner = self.config.repository.split("/", 1)[0]
            params["head"] = f"{owner}:{head_branch}"
        data = self._request("GET", f"/repos/{self.config.repository}/pulls", params=params)
        return list(data) if isinstance(data, list) else []

    def list_workflow_runs(self, per_page: int = 10) -> list[dict[str, Any]]:
        """Fetch recent GitHub Actions workflow runs."""
        data = self._request(
            "GET",
            f"/repos/{self.config.repository}/actions/runs",
            params={"per_page": str(per_page)},
        )
        if isinstance(data, dict):
            return list(data.get("workflow_runs", []))
        return []

    def create_or_get_pull_request(
        self,
        *,
        head_branch: str,
        base_branch: str = "main",
        title: str,
        body: str,
        draft: bool = False,
    ) -> dict[str, Any]:
        """Create a reviewable PR or return an existing open PR for the same branch."""
        existing = self.list_open_pull_requests(head_branch=head_branch)
        if existing:
            return {"action": "reused_existing", "pr": existing[0]}
        created = self._request(
            "POST",
            f"/repos/{self.config.repository}/pulls",
            json={
                "title": title,
                "head": head_branch,
                "base": base_branch,
                "body": body,
                "draft": draft,
            },
        )
        return {"action": "created", "pr": created}


def build_pr_body(record: dict[str, Any], changed_files: list[str] | None = None) -> str:
    """Format a clear engineering review description for automated PRs."""
    task_id = record.get("task_id", "LAB")
    title = record.get("task_title", task_id)
    status = str(record.get("status", "unknown")).upper()
    tests_line = (
        f"{record.get('tests_passed', 0)} passed, "
        f"{record.get('tests_failed', 0)} failed, "
        f"{record.get('tests_skipped', 0)} skipped"
    )
    lines = [
        f"## Automated Lab Run: `{task_id}` — {title}",
        "",
        "### What Changed",
        f"- Executed `{task_id}` via `python-engineering-lab-bot` (status: **{status}**).",
        f"- Recorded execution history, updated task registry, generated Markdown/JSON reports, and refreshed static dashboard data.",
    ]
    if changed_files:
        preview = changed_files[:15]
        lines.append(f"- Modified files ({len(changed_files)}): " + ", ".join(f"`{f}`" for f in preview))
    lines.extend(
        [
            "",
            "### Why It Changed",
            "Scheduled weekday execution of the next eligible task in `config/task_registry.yaml`.",
            "",
            "### Verification & Tests",
            f"- Automated unit tests: **{tests_line}**",
            f"- End-to-end duration: **{float(record.get('duration_ms', 0.0)) / 1000.0:.2f} s**",
        ]
    )
    bench = record.get("benchmark_summary")
    if bench and bench.get("measurements"):
        lines.extend(["", "### Benchmark Highlights"])
        fastest = min(bench["measurements"], key=lambda m: float(m["mean_ms"]))
        lines.append(
            f"- Suite `{bench['id']}` — fastest measured: **{fastest['implementation']}** "
            f"(`{fastest['mean_ms']:.4f} ms` mean, `{fastest['peak_memory_kb']:.1f} KB` peak heap)."
        )
    lines.extend(
        [
            "",
            "### Actual Report",
            f"- `{record.get('report_md_path') or 'reports/daily/'}`",
            "",
            "> Generated by `python-engineering-lab-bot`. Please review diff and benchmark evidence before merging into `main`.",
            "",
        ]
    )
    return "\n".join(lines)
