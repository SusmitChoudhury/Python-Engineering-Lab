"""Compiled regex extractors for URLs, ISO dates, semver tags, and IPv4 addresses."""

from __future__ import annotations

import ipaddress
import re

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-017",
    "title": "Compiled Entity Regex Extractors",
    "category": "automation",
    "problem_statement": (
        "Extract structured operational entities (URLs, ISO dates, semver versions, and "
        "validated IPv4 addresses) from free-form release notes or incident logs."
    ),
    "explanation": (
        "Pre-compiled regex patterns scan input text in one pass per entity class. "
        "Candidate IPv4 addresses are additionally verified with ipaddress.IPv4Address "
        "to filter out syntactically similar invalid octets such as 999.1.2.3."
    ),
    "time_complexity": "O(N) linear scan over text of length N",
    "space_complexity": "O(M) for M extracted matches",
    "applications": [
        "Release-note metadata extraction and dependency auditing",
        "Incident ticket enrichment from raw chat or log snippets",
        "Automated IOC (indicator of compromise) parsing",
    ],
    "limitations": [
        "Regex URL extraction strips trailing punctuation heuristically rather than full RFC parsing.",
        "ISO date regex checks format only; invalid calendar dates like 2026-02-31 need datetime validation.",
    ],
    "example_input": "text containing URL, 2026-12-01, v1.2.3, 10.0.0.1, and invalid 999.1.2.3",
    "example_output": "extracted valid URLs, dates, semver strings, and only valid IPv4 '10.0.0.1'",
}

_URL_RE = re.compile(r"https?://[^\s,)>\]\"']+")
_DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
_SEMVER_RE = re.compile(r"(?<![\d.])v?(\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?)(?![\d.])\b")
_IPV4_CANDIDATE_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")


def extract_entities(text: str) -> dict[str, list[str]]:
    """Extract URLs, ISO dates, semver tags, and validated IPv4 addresses."""
    urls = [u.rstrip(".;:") for u in _URL_RE.findall(text)]
    dates = _DATE_RE.findall(text)
    versions = _SEMVER_RE.findall(text)
    ipv4: list[str] = []
    for candidate in _IPV4_CANDIDATE_RE.findall(text):
        try:
            ipaddress.IPv4Address(candidate)
        except ipaddress.AddressValueError:
            continue
        ipv4.append(candidate)
    return {
        "urls": urls,
        "dates": dates,
        "semver": versions,
        "ipv4": ipv4,
    }


def run_experiment() -> dict:
    sample = (
        "Released v2.4.1 on 2026-12-10; docs at https://example.org/docs/v2. "
        "Nodes 10.20.0.5 and 192.168.1.10 healthy; ignored invalid 999.0.0.1."
    )
    entities = extract_entities(sample)
    return build_result(
        task_id="AU-017",
        title=str(EXPERIMENT_META["title"]),
        parameters={"text_length": len(sample)},
        metrics={**entities, "invalid_ip_filtered": "999.0.0.1" not in entities["ipv4"]},
        observations=[
            "Extracted URL, ISO date, semver, and IPv4 entities in single-pass regex scans.",
            "Secondary ipaddress.IPv4Address validation rejected out-of-range octet '999.0.0.1'.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
