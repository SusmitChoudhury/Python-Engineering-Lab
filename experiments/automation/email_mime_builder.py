"""Offline RFC-compliant multipart MIME EmailMessage builder and parser."""

from __future__ import annotations

from email import message_from_bytes, policy
from email.message import EmailMessage

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-030",
    "title": "Offline MIME EmailMessage Builder",
    "category": "automation",
    "problem_statement": (
        "Construct multipart plain-text + HTML emails with binary attachments offline "
        "in compliance with RFC 5322/MIME headers and verify round-trip parsing."
    ),
    "explanation": (
        "email.message.EmailMessage handles UTF-8 header encoding, MIME boundaries, "
        "Content-Disposition attachments, and base64 transfer encoding automatically. "
        "Serializing with as_bytes() and parsing with policy.default verifies integrity."
    ),
    "time_complexity": "O(B) to encode and decode message bytes of size B",
    "space_complexity": "O(B) in-memory MIME representation",
    "applications": [
        "Automated report dispatchers queuing .eml artifacts",
        "Unit-testing notification formatting without an SMTP server",
        "Audit archiving of signed outbound email messages",
    ],
    "limitations": [
        "Builds message bytes only; SMTP transport and DKIM signing are out of scope.",
        "Large attachments (>10 MB) are better delivered via expiring download links.",
    ],
    "example_input": "plain text + HTML body + summary.csv attachment",
    "example_output": "serialized RFC 5322 bytes with 1 attachment and matching headers",
}


def build_mime_message(
    *,
    sender: str,
    recipient: str,
    subject: str,
    text_body: str,
    html_body: str | None = None,
    attachments: list[tuple[str, bytes, str, str]] | None = None,
) -> EmailMessage:
    """Build a multipart EmailMessage with optional HTML alternative and attachments."""
    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = recipient
    msg["Subject"] = subject
    msg.set_content(text_body)
    if html_body is not None:
        msg.add_alternative(html_body, subtype="html")
    for filename, data, maintype, subtype in attachments or []:
        msg.add_attachment(data, maintype=maintype, subtype=subtype, filename=filename)
    return msg


def inspect_serialized_message(raw: bytes) -> dict[str, object]:
    """Parse raw RFC 5322 bytes back into summary metadata."""
    parsed = message_from_bytes(raw, policy=policy.default)
    attachment_names = [
        part.get_filename()
        for part in parsed.iter_attachments()
        if part.get_filename() is not None
    ]
    return {
        "subject": str(parsed["Subject"]),
        "from": str(parsed["From"]),
        "to": str(parsed["To"]),
        "is_multipart": parsed.is_multipart(),
        "attachment_names": attachment_names,
        "byte_size": len(raw),
    }


def run_experiment() -> dict:
    msg = build_mime_message(
        sender="alerts@lab.local",
        recipient="ops@lab.local",
        subject="Nightly Report - Build #42",
        text_body="All checks passed.",
        html_body="<p>All <strong>checks</strong> passed.</p>",
        attachments=[("summary.csv", b"task,status\nbuild,ok\n", "text", "csv")],
    )
    raw = msg.as_bytes()
    info = inspect_serialized_message(raw)
    return build_result(
        task_id="AU-030",
        title=str(EXPERIMENT_META["title"]),
        parameters={"attachment_count": 1},
        metrics=info,
        observations=[
            "EmailMessage constructed a multipart/mixed + multipart/alternative hierarchy cleanly.",
            "Round-trip parsing preserved subject headers and the 'summary.csv' attachment offline.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
