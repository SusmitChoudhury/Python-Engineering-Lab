"""Immutable self-validating Money, Email, and DateRange value objects."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-020",
    "title": "Immutable Domain Value Objects",
    "category": "software_architecture",
    "problem_statement": (
        "Eliminate primitive obsession bugs (float money, mixed currencies, malformed "
        "emails, inverted date spans) using immutable self-validating value objects."
    ),
    "explanation": (
        "Frozen dataclasses enforce invariants inside __post_init__ so invalid states "
        "are unrepresentable. Equality is structural by value, Money uses integer minor "
        "units to avoid float drift, and DateRange exposes overlap checks directly."
    ),
    "time_complexity": "O(1) construction and operations (O(len(email)) regex check)",
    "space_complexity": "O(1) per slotted immutable instance",
    "applications": [
        "Billing and ledger systems avoiding float rounding or USD+EUR errors",
        "Booking and scheduling engines checking interval overlaps safely",
        "API input boundaries converting raw strings into trusted domain types",
    ],
    "limitations": [
        "Email syntax regex checks format only, not mailbox deliverability.",
        "Currency conversion requires explicit FX rate tables outside Money.",
    ],
    "example_input": "Money(1250, 'USD') + Money(750, 'USD'); DateRange overlaps",
    "example_output": "Money(2000, 'USD'), currency mismatch rejected",
}

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@dataclass(frozen=True, slots=True)
class Money:
    cents: int
    currency: str

    def __post_init__(self) -> None:
        if len(self.currency) != 3 or not self.currency.isalpha():
            raise ValueError(f"invalid ISO currency code: {self.currency!r}")
        object.__setattr__(self, "currency", self.currency.upper())

    def __add__(self, other: Money) -> Money:
        if self.currency != other.currency:
            raise ValueError(f"currency mismatch: {self.currency} vs {other.currency}")
        return Money(self.cents + other.cents, self.currency)


@dataclass(frozen=True, slots=True)
class Email:
    address: str

    def __post_init__(self) -> None:
        normalized = self.address.strip().lower()
        if not _EMAIL_RE.match(normalized):
            raise ValueError(f"invalid email address: {self.address!r}")
        object.__setattr__(self, "address", normalized)


@dataclass(frozen=True, slots=True)
class DateRange:
    start: date
    end: date

    def __post_init__(self) -> None:
        if self.start > self.end:
            raise ValueError("start date must be <= end date")

    def days(self) -> int:
        return (self.end - self.start).days + 1

    def overlaps(self, other: DateRange) -> bool:
        return self.start <= other.end and other.start <= self.end


def run_experiment() -> dict:
    total = Money(1250, "usd") + Money(750, "USD")
    mismatch_blocked = False
    try:
        _ = Money(100, "USD") + Money(100, "EUR")
    except ValueError:
        mismatch_blocked = True

    email = Email("  Alice@Example.COM ")
    r1 = DateRange(date(2026, 5, 1), date(2026, 5, 10))
    r2 = DateRange(date(2026, 5, 8), date(2026, 5, 15))

    return build_result(
        task_id="SA-020",
        title=EXPERIMENT_META["title"],
        parameters={"currencies_tested": ["USD", "EUR"]},
        metrics={
            "sum_cents": total.cents,
            "sum_currency": total.currency,
            "currency_mismatch_blocked": mismatch_blocked,
            "normalized_email": email.address,
            "ranges_overlap": r1.overlaps(r2),
            "r1_days": r1.days(),
        },
        observations=[
            "Integer minor units prevented binary floating-point rounding drift.",
            "Post-init normalization made Email('  Alice@Example.COM ') equal Email('alice@example.com').",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
