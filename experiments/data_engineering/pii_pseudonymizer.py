"""Salted HMAC-SHA256 PII pseudonymizer, email masker, and token redactor."""

from __future__ import annotations

import hashlib
import hmac
import re

import pandas as pd

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-019",
    "title": "Salted PII Pseudonymizer & Redactor",
    "category": "data_engineering",
    "problem_statement": (
        "Transform personally identifiable fields (email, phone, free-text secrets) into "
        "join-safe pseudonymized tokens while masking display columns and stripping raw PII."
    ),
    "explanation": (
        "Uses keyed HMAC-SHA256 with a secret salt so identical emails yield stable tokens "
        "within an environment without exposing plain values or allowing unsalted rainbow-table "
        "reversal. Applies regex redaction on free-text notes."
    ),
    "time_complexity": "O(n * L) over records n and average field length L",
    "space_complexity": "O(n) copied anonymized DataFrame",
    "applications": [
        "GDPR/CCPA analytics export de-identification",
        "Lower-environment staging database anonymization",
        "Privacy-preserving cross-table customer joins",
    ],
    "limitations": [
        "Salt rotation invalidates join compatibility unless historical mapping is retained.",
        "Free-text regex redaction can miss unusual international phone formats.",
    ],
    "example_input": "5 customer records with email, phone, and free-text notes",
    "example_output": "Pseudonymized tokens, masked emails, and redacted phone numbers",
}

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"\b(?:\+?\d{1,3}[-.\s]?)?(?:\d{3}[-.\s]?){2}\d{4}\b")


def salted_token(value: str, salt: str, length: int = 16) -> str:
    digest = hmac.new(
        salt.encode("utf-8"),
        value.strip().lower().encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"tok_{digest[:length]}"


def mask_email(email: str) -> str:
    local, _, domain = email.strip().partition("@")
    if not domain:
        return "***"
    prefix = local[:1] if local else ""
    return f"{prefix}***@{domain.lower()}"


def redact_text(text: str) -> str:
    text = _EMAIL_RE.sub("[EMAIL]", text)
    return _PHONE_RE.sub("[PHONE]", text)


def pseudonymize_frame(df: pd.DataFrame, salt: str) -> pd.DataFrame:
    out = df.copy()
    out["email_token"] = out["email"].astype(str).map(lambda v: salted_token(v, salt))
    out["email_masked"] = out["email"].astype(str).map(mask_email)
    out["phone_token"] = out["phone"].astype(str).map(lambda v: salted_token(v, salt))
    out["notes_redacted"] = out["notes"].astype(str).map(redact_text)
    return out.drop(columns=["email", "phone", "notes"])


def run_experiment() -> dict:
    raw = pd.DataFrame(
        [
            {"user_id": 1, "email": "Alice@Example.com", "phone": "555-123-4567", "notes": "Call 555-123-4567"},
            {"user_id": 2, "email": "bob@example.com", "phone": "555-234-5678", "notes": "Email bob@example.com"},
            {"user_id": 3, "email": "alice@example.com", "phone": "555-123-4567", "notes": "No PII here"},
            {"user_id": 4, "email": "carol@org.io", "phone": "555-345-6789", "notes": "Ping carol@org.io"},
            {"user_id": 5, "email": "dan@org.io", "phone": "555-456-7890", "notes": "Verified account"},
        ]
    )
    anon = pseudonymize_frame(raw, salt="demo-salt-key-2025")
    raw_emails_present = any("@example.com" in str(v).lower() for v in anon["notes_redacted"])
    return build_result(
        task_id="DE-019",
        title=str(EXPERIMENT_META["title"]),
        parameters={"rows": len(raw), "token_length": 16},
        metrics={
            "output_columns": list(anon.columns),
            "unique_email_tokens": int(anon["email_token"].nunique()),
            "raw_email_leaked_in_notes": raw_emails_present,
            "duplicate_tokens_preserved": bool(anon.loc[0, "email_token"] == anon.loc[2, "email_token"]),
        },
        observations=[
            "Case-insensitive normalization produced identical tokens for Alice@Example.com and alice@example.com.",
            "All raw email and phone columns were dropped after salted HMAC tokenization.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
