"""Offline HS256 JWT encoder, signature verifier, and expiry validator."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-009",
    "title": "Offline HS256 JWT Codec",
    "category": "security_cryptography",
    "problem_statement": (
        "Issue and verify compact HS256 JSON Web Tokens offline, enforcing strict algorithm "
        "pinning (rejecting 'none'), constant-time signature checks, and exp/nbf claims."
    ),
    "explanation": (
        "Encodes header and payload as compact UTF-8 JSON serialized with unpadded base64url, "
        "joins them with '.', and signs the ASCII signing input via HMAC-SHA256. Verification "
        "rejects unexpected alg values before validating the MAC and timestamp claims."
    ),
    "time_complexity": "O(n) over token length",
    "space_complexity": "O(n) decoded header/payload JSON",
    "applications": [
        "Stateless service-to-service session tokens",
        "Testing JWT 'alg: none' rejection defenses",
        "Offline claims auditing and expiry verification",
    ],
    "limitations": [
        "Symmetric HS256 only; asymmetric RS256/EdDSA requires third-party or OS crypto.",
        "Does not implement revocation lists (jti blocklists) or JWKS key discovery.",
    ],
    "example_input": "encode_jwt({'sub': 'alice', 'exp': 2000}, secret)",
    "example_output": "header.payload.signature verified strictly against alg=HS256",
}


def _b64u_enc(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64u_dec(text: str) -> bytes:
    padded = text + "=" * ((4 - len(text) % 4) % 4)
    return base64.urlsafe_b64decode(padded.encode("ascii"))


def encode_jwt_hs256(claims: dict[str, Any], secret: bytes) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    h_part = _b64u_enc(json.dumps(header, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    p_part = _b64u_enc(json.dumps(claims, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    signing_input = f"{h_part}.{p_part}".encode("ascii")
    sig = hmac.new(secret, signing_input, hashlib.sha256).digest()
    return f"{h_part}.{p_part}.{_b64u_enc(sig)}"


def decode_jwt_hs256(
    token: str, secret: bytes, *, now: int, leeway_sec: int = 0
) -> dict[str, Any]:
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("JWT must contain exactly 3 dot-separated segments")
    h_part, p_part, s_part = parts
    header = json.loads(_b64u_dec(h_part).decode("utf-8"))
    if header.get("alg") != "HS256":
        raise ValueError(f"Rejected unexpected JWT algorithm: {header.get('alg')!r}")
    signing_input = f"{h_part}.{p_part}".encode("ascii")
    expected_sig = _b64u_enc(hmac.new(secret, signing_input, hashlib.sha256).digest())
    if not hmac.compare_digest(expected_sig, s_part):
        raise ValueError("Invalid JWT signature")
    payload: dict[str, Any] = json.loads(_b64u_dec(p_part).decode("utf-8"))
    if "exp" in payload and now > int(payload["exp"]) + leeway_sec:
        raise ValueError("JWT has expired")
    if "nbf" in payload and now < int(payload["nbf"]) - leeway_sec:
        raise ValueError("JWT is not yet valid")
    return payload


def run_experiment() -> dict[str, Any]:
    secret = b"jwt-hs256-offline-demo-key"
    token = encode_jwt_hs256({"sub": "u-42", "role": "viewer", "nbf": 1000, "exp": 1600}, secret)
    claims = decode_jwt_hs256(token, secret, now=1200)
    none_header = _b64u_enc(b'{"alg":"none","typ":"JWT"}')
    forged_none = f"{none_header}.{token.split('.')[1]}."
    rejected_none = False
    try:
        decode_jwt_hs256(forged_none, secret, now=1200)
    except ValueError:
        rejected_none = True
    rejected_exp = False
    try:
        decode_jwt_hs256(token, secret, now=1700)
    except ValueError:
        rejected_exp = True
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"alg": "HS256", "exp": 1600, "nbf": 1000},
        metrics={
            "verified_sub": claims["sub"],
            "token_length": len(token),
            "rejected_alg_none": rejected_none,
            "rejected_expired": rejected_exp,
        },
        observations=[
            "Valid HS256 token passed signature and nbf/exp checks.",
            "Algorithm-confusion ('alg: none') and expired tokens were both rejected.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
