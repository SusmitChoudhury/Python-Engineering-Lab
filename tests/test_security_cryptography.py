"""Unit tests for Security & Cryptography experiments (SC-001 through SC-031)."""

from __future__ import annotations

import importlib
from pathlib import Path

import pytest
from experiments.security_cryptography.bruteforce_guard import BruteForceGuard
from experiments.security_cryptography.cert_expiry_monitor import classify_certificates
from experiments.security_cryptography.csv_formula_sanitizer import sanitize_csv_cell
from experiments.security_cryptography.extended_euclid import mod_inverse
from experiments.security_cryptography.hmac_auth import sign_request, verify_request
from experiments.security_cryptography.jwt_hs256 import decode_jwt_hs256, encode_jwt_hs256
from experiments.security_cryptography.manifest_signer import sign_directory, verify_directory
from experiments.security_cryptography.nonce_replay_guard import NonceReplayGuard
from experiments.security_cryptography.security_headers_audit import audit_security_headers
from experiments.security_cryptography.shamir_secret_sharing import reconstruct_secret, split_secret
from experiments.security_cryptography.totp_generator import generate_totp, verify_totp

SC_MODULES: list[tuple[str, str]] = [
    ("constant_time_compare", "SC-001"),
    ("hmac_auth", "SC-002"),
    ("pbkdf2_kdf", "SC-003"),
    ("password_entropy", "SC-004"),
    ("classical_ciphers", "SC-005"),
    ("freq_analysis", "SC-006"),
    ("safe_encodings", "SC-007"),
    ("totp_generator", "SC-008"),
    ("jwt_hs256", "SC-009"),
    ("csrf_tokens", "SC-010"),
    ("path_sanitizer", "SC-011"),
    ("sql_ast_audit", "SC-012"),
    ("command_guard", "SC-013"),
    ("csv_formula_sanitizer", "SC-014"),
    ("html_xss_builder", "SC-015"),
    ("ssrf_allowlist", "SC-016"),
    ("secret_leak_scanner", "SC-017"),
    ("key_rotation", "SC-018"),
    ("shamir_secret_sharing", "SC-019"),
    ("diffie_hellman_demo", "SC-020"),
    ("extended_euclid", "SC-021"),
    ("miller_rabin", "SC-022"),
    ("rsa_toy_educational", "SC-023"),
    ("blocklist_bloom", "SC-024"),
    ("rbac_evaluator", "SC-025"),
    ("abac_policy", "SC-026"),
    ("bruteforce_guard", "SC-027"),
    ("cert_expiry_monitor", "SC-028"),
    ("nonce_replay_guard", "SC-029"),
    ("manifest_signer", "SC-030"),
    ("security_headers_audit", "SC-031"),
]


@pytest.mark.parametrize("stem,tid", SC_MODULES, ids=[s for s, _ in SC_MODULES])
def test_security_cryptography_experiment_runs(stem: str, tid: str) -> None:
    mod = importlib.import_module(f"experiments.security_cryptography.{stem}")
    res = mod.run_experiment()
    assert res["status"] == "ok"
    assert res["task_id"] == tid
    assert res["metrics"]
    assert res["observations"]
    assert res["limitations"]


def test_hmac_totp_jwt_and_shamir() -> None:
    sig = sign_request(b"secret-key", "GET", "/items", b"", 1700000000)
    assert verify_request(b"secret-key", "GET", "/items", b"", 1700000000, sig, now=1700000005)[0] is True
    assert verify_request(b"wrong-key", "GET", "/items", b"", 1700000000, sig, now=1700000005)[0] is False

    code = generate_totp(b"12345678901234567890", 59, digits=8)
    assert code == "94287082"
    assert verify_totp(b"12345678901234567890", code, 59, digits=8)

    token = encode_jwt_hs256({"sub": "u1", "exp": 2000}, b"jwt-key")
    assert decode_jwt_hs256(token, b"jwt-key", now=1000)["sub"] == "u1"

    shares = split_secret(12345, threshold=3, n_shares=5)
    assert reconstruct_secret(shares[:3]) == 12345
    assert mod_inverse(3, 11) == 4


def test_sanitizers_guards_and_manifest_signer(tmp_path: Path) -> None:
    assert sanitize_csv_cell("=CMD()").startswith("'")
    guard = BruteForceGuard(threshold=2, base_lockout_s=10.0)
    guard.record_failure("u:1", now=0.0)
    guard.record_failure("u:1", now=1.0)
    assert guard.is_allowed("u:1", now=5.0)[0] is False
    assert guard.is_allowed("u:1", now=15.0)[0] is True

    replay = NonceReplayGuard(window_seconds=20.0)
    assert replay.accept("n1", 100.0, 101.0)[0] is True
    assert replay.accept("n1", 100.0, 102.0)[0] is False

    (tmp_path / "a.txt").write_text("clean", encoding="utf-8")
    manifest = sign_directory(tmp_path, b"k")
    assert verify_directory(tmp_path, manifest, b"k")[0] is True
    (tmp_path / "a.txt").write_text("dirty", encoding="utf-8")
    assert verify_directory(tmp_path, manifest, b"k")[0] is False

    certs = classify_certificates([{"domain": "a", "not_after": "2026-12-20T00:00:00Z"}], now_iso="2026-12-23T00:00:00Z")
    assert certs[0]["severity"] == "expired"
    assert audit_security_headers({"X-Content-Type-Options": "nosniff"})["score_pct"] == 20.0
