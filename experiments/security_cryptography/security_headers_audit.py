"""HTTP response security headers compliance scorer."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-031",
    "title": "HTTP Security Headers Compliance Audit",
    "category": "security_cryptography",
    "problem_statement": (
        "Audit static and API HTTP response header maps against baseline hardening controls "
        "such as CSP, HSTS, X-Content-Type-Options, X-Frame-Options, and Referrer-Policy."
    ),
    "explanation": (
        "Normalizes header names case-insensitively and evaluates exact/prefix expectations "
        "across five core security headers, returning a percentage compliance score and "
        "actionable remediation list."
    ),
    "time_complexity": "O(H) header checks",
    "space_complexity": "O(H) normalized header map",
    "applications": [
        "CI verification of Netlify/CDN security headers",
        "API gateway baseline hardening checks",
        "Automated security posture reporting",
    ],
    "limitations": [
        "Header presence checks do not validate complex CSP directive semantics.",
        "HSTS applies only over HTTPS origins.",
    ],
    "example_input": "Baseline static site headers vs hardened header map",
    "example_output": "baseline=40%, hardened=100%",
}

REQUIRED_RULES: dict[str, tuple[str, str]] = {
    "x-content-type-options": ("exact", "nosniff"),
    "x-frame-options": ("in", "DENY|SAMEORIGIN"),
    "referrer-policy": ("nonempty", ""),
    "content-security-policy": ("nonempty", ""),
    "strict-transport-security": ("contains", "max-age="),
}


def audit_security_headers(headers: dict[str, str]) -> dict[str, object]:
    norm = {k.lower(): v.strip() for k, v in headers.items()}
    passed: list[str] = []
    missing: list[str] = []

    for header, (mode, expected) in REQUIRED_RULES.items():
        val = norm.get(header, "")
        ok = False
        if mode == "exact":
            ok = val.lower() == expected.lower()
        elif mode == "in":
            ok = val.upper() in expected.split("|")
        elif mode == "contains":
            ok = expected in val.lower()
        elif mode == "nonempty":
            ok = bool(val)
        if ok:
            passed.append(header)
        else:
            missing.append(header)

    score = round((len(passed) / len(REQUIRED_RULES)) * 100.0, 1)
    return {"score_pct": score, "passed": passed, "missing_or_weak": missing}


def run_experiment() -> dict:
    weak = {"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY"}
    strong = {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Content-Security-Policy": "default-src 'self'",
        "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    }
    res_weak = audit_security_headers(weak)
    res_strong = audit_security_headers(strong)

    return build_result(
        task_id="SC-031",
        title=str(EXPERIMENT_META["title"]),
        parameters={"rules_checked": len(REQUIRED_RULES)},
        metrics={
            "weak_score_pct": res_weak["score_pct"],
            "weak_missing_count": len(res_weak["missing_or_weak"]),  # type: ignore[arg-type]
            "hardened_score_pct": res_strong["score_pct"],
        },
        observations=[
            f"Hardened response headers scored {res_strong['score_pct']}% vs {res_weak['score_pct']}% on minimal defaults.",
            "Case-insensitive normalization handles proxy/CDN header casing variations cleanly.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
