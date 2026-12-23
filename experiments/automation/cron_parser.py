"""Five-field cron expression parser, matcher, and next-run calculator."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-010",
    "title": "5-Field Cron Parser and Next-Run",
    "category": "automation",
    "problem_statement": (
        "Parse standard 5-field cron schedules (minute, hour, day, month, weekday), "
        "check whether a timestamp matches, and find the next matching execution minute."
    ),
    "explanation": (
        "Each field expands wildcard (*), list (,), range (-), and step (/) syntax "
        "into a validated frozenset of integers. Advancing minute-by-minute from the "
        "rounded anchor finds the next match within a bounded search horizon."
    ),
    "time_complexity": "O(F) field expansion; next-run worst-case bounded scan (<= 1 year)",
    "space_complexity": "O(1) bounded integer sets across the 5 cron fields",
    "applications": [
        "Job scheduler validation before deploying cron entries",
        "Dry-run previewing of upcoming backup or report timestamps",
        "Self-contained task runners without external cron dependencies",
    ],
    "limitations": [
        "Does not handle named months/weekdays (JAN, MON) or timezone DST transitions.",
        "Day-of-month and day-of-week use logical AND matching here.",
    ],
    "example_input": "cron='*/15 9-17 * * 1-5', after=2026-12-01T08:50",
    "example_output": "next_run=2026-12-01T09:00",
}

_FIELD_BOUNDS = (
    (0, 59),  # minute
    (0, 23),  # hour
    (1, 31),  # day of month
    (1, 12),  # month
    (0, 6),   # weekday (0=Sunday .. 6=Saturday)
)


def _expand_field(expr: str, low: int, high: int) -> frozenset[int]:
    result: set[int] = set()
    for part in expr.split(","):
        if "/" in part:
            base, step_str = part.split("/", 1)
            step = int(step_str)
            if step <= 0:
                raise ValueError(f"step must be positive in '{part}'")
        else:
            base, step = part, 1

        if base == "*":
            start, end = low, high
        elif "-" in base:
            s_str, e_str = base.split("-", 1)
            start, end = int(s_str), int(e_str)
        else:
            val = int(base)
            start, end = val, (high if "/" in part else val)

        if start < low or end > high or start > end:
            raise ValueError(f"value out of bounds [{low}, {high}] in '{part}'")
        result.update(range(start, end + 1, step))
    return frozenset(result)


@dataclass(frozen=True, slots=True)
class CronSchedule:
    minutes: frozenset[int]
    hours: frozenset[int]
    days: frozenset[int]
    months: frozenset[int]
    weekdays: frozenset[int]

    @classmethod
    def parse(cls, expression: str) -> CronSchedule:
        parts = expression.split()
        if len(parts) != 5:
            raise ValueError(f"expected 5 cron fields, got {len(parts)}")
        expanded = [
            _expand_field(part, low, high)
            for part, (low, high) in zip(parts, _FIELD_BOUNDS, strict=True)
        ]
        return cls(*expanded)

    def matches(self, dt: datetime) -> bool:
        cron_weekday = (dt.weekday() + 1) % 7
        return (
            dt.minute in self.minutes
            and dt.hour in self.hours
            and dt.day in self.days
            and dt.month in self.months
            and cron_weekday in self.weekdays
        )

    def next_run(self, after: datetime, *, max_minutes: int = 527_040) -> datetime:
        candidate = (after + timedelta(minutes=1)).replace(second=0, microsecond=0)
        for _ in range(max_minutes):
            if self.matches(candidate):
                return candidate
            candidate += timedelta(minutes=1)
        raise ValueError("no matching cron timestamp found within search window")


def run_experiment() -> dict:
    schedule = CronSchedule.parse("*/15 9-17 * * 1-5")
    anchor = datetime(2026, 12, 1, 8, 50)
    upcoming: list[str] = []
    cursor = anchor
    for _ in range(4):
        cursor = schedule.next_run(cursor)
        upcoming.append(cursor.isoformat(timespec="minutes"))
    return build_result(
        task_id="AU-010",
        title=str(EXPERIMENT_META["title"]),
        parameters={"expression": "*/15 9-17 * * 1-5", "anchor": anchor.isoformat(timespec="minutes")},
        metrics={
            "upcoming_runs": upcoming,
            "matches_first": schedule.matches(datetime(2026, 12, 1, 9, 0)),
            "matches_weekend": schedule.matches(datetime(2026, 12, 5, 9, 0)),
        },
        observations=[
            "Expanded step, range, and wildcard fields into immutable frozensets for O(1) matching.",
            "Skipped Saturday timestamps cleanly while enumerating 15-minute weekday slots.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
