"""Task registry loading, strict validation, prioritization, and atomic persistence."""

from __future__ import annotations

import re
import shlex
from pathlib import Path
from typing import Any

import yaml

from lab.config import REGISTRY_PATH, REPO_ROOT, atomic_write_text, safe_resolve_path
from lab.models import VALID_CATEGORIES, VALID_STATUSES, TaskSpec

TASK_ID_PATTERN = re.compile(r"^[A-Z]{2,5}-\d{3}$")


class RegistryValidationError(ValueError):
    """Raised when the task registry fails structural or safety validation."""


def load_registry(path: Path = REGISTRY_PATH) -> tuple[dict[str, Any], list[TaskSpec]]:
    """Load YAML task registry and parse tasks."""
    if not path.exists():
        raise FileNotFoundError(f"Task registry not found: {path}")
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise RegistryValidationError("Task registry root must be a YAML mapping.")
    raw_tasks = raw.get("tasks")
    if not isinstance(raw_tasks, list):
        raise RegistryValidationError("Task registry must contain a 'tasks' list.")
    meta = {k: v for k, v in raw.items() if k != "tasks"}
    tasks = [TaskSpec.from_dict(item) for item in raw_tasks]
    return meta, tasks


def validate_test_command(command: str, repo_root: Path = REPO_ROOT) -> list[str]:
    """Ensure test_command is strictly a safe pytest invocation targeting tests/."""
    errors: list[str] = []
    if not command.strip():
        errors.append("test_command must not be empty")
        return errors
    try:
        tokens = shlex.split(command)
    except ValueError as exc:
        return [f"test_command could not be parsed: {exc}"]

    if not tokens:
        return ["test_command parsed to zero tokens"]

    # Allow only `pytest ...` or `python -m pytest ...`
    valid_prefix = tokens[0] == "pytest" or (
        len(tokens) >= 3 and tokens[0] in {"python", "python3"} and tokens[1:3] == ["-m", "pytest"]
    )
    if not valid_prefix:
        errors.append(
            f"test_command must start with 'pytest' or 'python -m pytest', got {tokens[0]!r}"
        )

    for tok in tokens:
        if any(char in tok for char in (";", "|", "&", "`", "$(", ">", "<")):
            errors.append(f"Disallowed shell metacharacter in test_command token: {tok!r}")
        if tok.startswith("tests/"):
            base_target = tok.split("::", 1)[0]
            try:
                safe_resolve_path(base_target, repo_root)
            except ValueError as exc:
                errors.append(str(exc))
    return errors


def validate_registry(
    tasks: list[TaskSpec],
    repo_root: Path = REPO_ROOT,
    check_files_exist: bool = True,
) -> list[str]:
    """Validate all tasks for uniqueness, allowed enums, safe paths, and commands."""
    errors: list[str] = []
    seen_ids: set[str] = set()
    seen_scripts: set[str] = set()

    for idx, task in enumerate(tasks):
        prefix = f"tasks[{idx}] ({task.id})"
        if not TASK_ID_PATTERN.match(task.id):
            errors.append(f"{prefix}: invalid task ID format (expected e.g. DS-001)")
        if task.id in seen_ids:
            errors.append(f"{prefix}: duplicate task ID")
        seen_ids.add(task.id)

        if task.category not in VALID_CATEGORIES:
            errors.append(
                f"{prefix}: invalid category {task.category!r} (expected one of {VALID_CATEGORIES})"
            )
        if task.status not in VALID_STATUSES:
            errors.append(
                f"{prefix}: invalid status {task.status!r} (expected one of {VALID_STATUSES})"
            )
        if not (1 <= task.priority <= 100):
            errors.append(f"{prefix}: priority must be between 1 and 100, got {task.priority}")
        if task.max_retries < 0 or task.max_retries > 5:
            errors.append(f"{prefix}: max_retries must be between 0 and 5")
        if task.timeout_seconds < 5 or task.timeout_seconds > 600:
            errors.append(f"{prefix}: timeout_seconds must be between 5 and 600")
        if not task.title.strip() or not task.description.strip():
            errors.append(f"{prefix}: title and description are required")

        try:
            script_path = safe_resolve_path(task.execution_script, repo_root)
            if check_files_exist and not script_path.is_file():
                errors.append(
                    f"{prefix}: execution_script does not exist: {task.execution_script}"
                )
        except ValueError as exc:
            errors.append(f"{prefix}: {exc}")

        if task.execution_script in seen_scripts:
            errors.append(f"{prefix}: duplicate execution_script {task.execution_script}")
        seen_scripts.add(task.execution_script)

        cmd_errors = validate_test_command(task.test_command, repo_root)
        for err in cmd_errors:
            errors.append(f"{prefix}: {err}")

    return errors


def select_next_task(
    tasks: list[TaskSpec],
    completed_or_attempted_keys: set[str] | None = None,
    run_date_utc: str | None = None,
    allow_retry_failed: bool = True,
) -> TaskSpec | None:
    """Select highest-priority eligible task (lowest priority number first).

    Rules:
    - 'pending' tasks are always eligible unless already executed on `run_date_utc`.
    - 'failed' tasks are eligible only when `allow_retry_failed` is True and
      `attempts < max_retries + 1` and not already attempted on `run_date_utc`.
    - Tie-break deterministically by category order then task ID.
    """
    keys = completed_or_attempted_keys or set()
    category_rank = {name: i for i, name in enumerate(VALID_CATEGORIES)}

    candidates: list[TaskSpec] = []
    for task in tasks:
        dedup_key = f"{task.id}:{run_date_utc}" if run_date_utc else None
        if dedup_key and dedup_key in keys:
            continue
        if task.status == "pending":
            candidates.append(task)
        elif (
            allow_retry_failed
            and task.status == "failed"
            and task.attempts <= task.max_retries
        ):
            candidates.append(task)

    if not candidates:
        return None

    candidates.sort(
        key=lambda t: (
            t.priority,
            0 if t.status == "pending" else 1,
            category_rank.get(t.category, 99),
            t.id,
        )
    )
    return candidates[0]


def save_registry(
    meta: dict[str, Any],
    tasks: list[TaskSpec],
    path: Path = REGISTRY_PATH,
) -> None:
    """Persist registry atomically in deterministic YAML layout."""
    payload = {
        **meta,
        "tasks": [task.to_dict() for task in tasks],
    }
    rendered = yaml.safe_dump(
        payload,
        sort_keys=False,
        allow_unicode=True,
        width=100,
    )
    atomic_write_text(path, rendered)
