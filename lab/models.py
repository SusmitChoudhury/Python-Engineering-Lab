"""Typed domain models for Python Engineering Lab."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

VALID_CATEGORIES: tuple[str, ...] = (
    "data_structures",
    "algorithms",
    "python_internals",
    "automation",
    "data_engineering",
    "ml_engineering",
    "systems_networking",
    "security_cryptography",
    "numerical_scientific",
    "software_architecture",
    "testing_quality",
    "text_nlp_databases",
)

CATEGORY_LABELS: dict[str, str] = {
    "data_structures": "Data Structures",
    "algorithms": "Algorithms",
    "python_internals": "Python Internals",
    "automation": "Automation",
    "data_engineering": "Data Engineering",
    "ml_engineering": "Machine Learning Engineering",
    "systems_networking": "Systems & Networking",
    "security_cryptography": "Security & Cryptography",
    "numerical_scientific": "Numerical & Scientific Computing",
    "software_architecture": "Software Architecture & Patterns",
    "testing_quality": "Testing & Code Quality",
    "text_nlp_databases": "Text, NLP & Storage Engines",
}

VALID_STATUSES: tuple[str, ...] = (
    "pending",
    "in_progress",
    "completed",
    "failed",
    "skipped",
)


@dataclass
class TaskSpec:
    """Definition and mutable runtime tracking for a single lab task."""

    id: str
    title: str
    category: str
    description: str
    module: str
    execution_script: str
    dependencies: list[str] = field(default_factory=list)
    test_command: str = ""
    expected_output: dict[str, Any] = field(default_factory=dict)
    priority: int = 50
    status: str = "pending"
    benchmark_id: str | None = None
    last_executed_at: str | None = None
    last_duration_ms: float | None = None
    attempts: int = 0
    max_retries: int = 2
    timeout_seconds: int = 120
    last_error: str | None = None
    last_report_path: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> TaskSpec:
        return cls(
            id=str(raw["id"]),
            title=str(raw["title"]),
            category=str(raw["category"]),
            description=str(raw["description"]),
            module=str(raw["module"]),
            execution_script=str(raw["execution_script"]),
            dependencies=[str(d) for d in raw.get("dependencies", [])],
            test_command=str(raw.get("test_command", "")),
            expected_output=dict(raw.get("expected_output", {})),
            priority=int(raw.get("priority", 50)),
            status=str(raw.get("status", "pending")),
            benchmark_id=str(raw["benchmark_id"]) if raw.get("benchmark_id") else None,
            last_executed_at=(
                str(raw["last_executed_at"]) if raw.get("last_executed_at") else None
            ),
            last_duration_ms=(
                float(raw["last_duration_ms"])
                if raw.get("last_duration_ms") is not None
                else None
            ),
            attempts=int(raw.get("attempts", 0)),
            max_retries=int(raw.get("max_retries", 2)),
            timeout_seconds=int(raw.get("timeout_seconds", 120)),
            last_error=str(raw["last_error"]) if raw.get("last_error") else None,
            last_report_path=(
                str(raw["last_report_path"]) if raw.get("last_report_path") else None
            ),
        )


@dataclass
class ExecutionRecord:
    """Immutable audit record of a single task execution attempt."""

    run_id: str
    dedup_key: str
    task_id: str
    task_title: str
    category: str
    trigger: str
    status: str  # "completed" | "failed" | "skipped"
    started_at: str
    finished_at: str
    duration_ms: float
    attempts: int
    exit_code: int
    tests_passed: int = 0
    tests_failed: int = 0
    tests_skipped: int = 0
    tests_total: int = 0
    experiment_output: dict[str, Any] = field(default_factory=dict)
    benchmark_summary: dict[str, Any] | None = None
    validation_errors: list[str] = field(default_factory=list)
    error_message: str | None = None
    stdout_excerpt: str = ""
    stderr_excerpt: str = ""
    report_md_path: str | None = None
    report_json_path: str | None = None
    pr_url: str | None = None
    environment: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class NotificationResult:
    """Outcome of attempting to deliver an email notification."""

    sent: bool
    status: str  # "sent" | "not_configured" | "duplicate_skipped" | "noop_skipped" | "failed"
    kind: str
    reason: str
    dedup_hash: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
