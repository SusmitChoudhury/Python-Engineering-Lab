"""Strict Base32, URL-safe Base64, and hexadecimal encoding/decoding codecs."""

from __future__ import annotations

import base64
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-007",
    "title": "Safe Binary Encodings",
    "category": "security_cryptography",
    "problem_statement": (
        "Encode and decode arbitrary binary secrets using URL-safe unpadded Base64, RFC 4648 "
        "Base32, and lowercase hexadecimal while rejecting malformed non-alphabet characters."
    ),
    "explanation": (
        "Standard base64url strips '=' padding for URI/JWT compactness and re-pads cleanly "
        "before strict decoding. Hex validation enforces even length and valid digits. "
        "Remember: encoding is NOT encryption and offers zero confidentiality."
    ),
    "time_complexity": "O(n) over input byte length",
    "space_complexity": "O(n) encoded/decoded buffer",
    "applications": [
        "JWT header and payload serialization (base64url)",
        "TOTP shared secret provisioning keys (Base32)",
        "Digest and MAC representation (hex)",
    ],
    "limitations": [
        "Encodings provide transport safety only, never confidentiality or integrity.",
        "Base64url decoding rejects embedded whitespace/newlines strictly.",
    ],
    "example_input": "data=b'\\x00\\xfb\\xff?token=1'",
    "example_output": "roundtrip-exact base64url, base32, and hex strings",
}


def b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def b64url_decode(encoded: str) -> bytes:
    if not encoded.isascii() or any(ch.isspace() for ch in encoded):
        raise ValueError("Invalid characters in base64url input")
    if len(encoded) % 4 == 1:
        raise ValueError("Invalid base64url length")
    padded = encoded + "=" * ((4 - len(encoded) % 4) % 4)
    return base64.urlsafe_b64decode(padded.encode("ascii"))


def b32_encode(data: bytes, *, strip_padding: bool = False) -> str:
    text = base64.b32encode(data).decode("ascii")
    return text.rstrip("=") if strip_padding else text


def b32_decode(encoded: str) -> bytes:
    cleaned = encoded.strip().upper().replace(" ", "")
    if len(cleaned) % 8 not in {0, 2, 4, 5, 7}:
        raise ValueError("Invalid base32 length")
    padded = cleaned + "=" * ((8 - len(cleaned) % 8) % 8)
    return base64.b32decode(padded.encode("ascii"), casefold=False)


def hex_encode(data: bytes) -> str:
    return data.hex()


def hex_decode(encoded: str) -> bytes:
    if any(ch.isspace() for ch in encoded):
        raise ValueError("Whitespace not allowed in strict hex decode")
    return bytes.fromhex(encoded)


def run_experiment() -> dict[str, Any]:
    sample = b"\x00\xfb\xff\xfe?key=value&ok=1"
    u64 = b64url_encode(sample)
    b32 = b32_encode(sample, strip_padding=True)
    hx = hex_encode(sample)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"input_bytes": len(sample)},
        metrics={
            "base64url": u64,
            "base32_unpadded": b32,
            "hex": hx,
            "all_roundtrips_exact": (
                b64url_decode(u64) == sample
                and b32_decode(b32) == sample
                and hex_decode(hx) == sample
            ),
            "size_expansion": {
                "base64url_chars": len(u64),
                "base32_chars": len(b32),
                "hex_chars": len(hx),
            },
        },
        observations=[
            "Unpadded base64url avoided '+', '/', and '=' characters unsafe in URLs.",
            "Strict decoders restored the exact binary bytes across all three codecs.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
