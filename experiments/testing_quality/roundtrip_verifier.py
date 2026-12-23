"""Codec encode/decode round-trip invariant verifier across edge-case inputs."""

from __future__ import annotations

import base64
import json
from collections.abc import Callable
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-029",
    "title": "Roundtrip Verifier",
    "category": "testing_quality",
    "problem_statement": (
        "Check that reversible encoders and decoders satisfy decode(encode(x)) == x "
        "across diverse payloads including empties, Unicode, nesting, and numbers."
    ),
    "explanation": (
        "Round-trip testing validates lossless codecs, serializers, and formatters without "
        "maintaining hand-crafted expected byte tables. Detecting even one mismatch catches "
        "escaping bugs, truncation, or type coercion early."
    ),
    "time_complexity": "O(N * S) for N payloads of size S",
    "space_complexity": "O(S) for encoded intermediate form",
    "applications": [
        "Verifying compression codecs (RLE, LZW, varint, BWT)",
        "Testing JSON/Base64/CSV serialization layers",
        "Checking database row mappers for lossless persistence",
    ],
    "limitations": [
        "Does not detect symmetric bugs shared by both encode and decode.",
        "Floating-point NaN or dict ordering may need custom equality predicates.",
    ],
    "example_input": "JSON+Base64 codec vs lossy int-only string codec",
    "example_output": "Round-trip pass count and first mismatch witness",
}


def verify_roundtrip[T, E](
    encode: Callable[[T], E],
    decode: Callable[[E], T],
    samples: list[T],
    *,
    eq: Callable[[T, T], bool] | None = None,
) -> dict[str, Any]:
    """Assert decode(encode(x)) equals x for every sample."""
    compare = eq or (lambda a, b: a == b)
    mismatches: list[dict[str, str]] = []
    for sample in samples:
        try:
            encoded = encode(sample)
            decoded = decode(encoded)
            if not compare(sample, decoded):
                mismatches.append({"input": repr(sample), "decoded": repr(decoded)})
        except Exception as exc:
            mismatches.append({"input": repr(sample), "error": f"{type(exc).__name__}: {exc}"})
    return {
        "tested": len(samples),
        "passed": len(samples) - len(mismatches),
        "lossless": not mismatches,
        "mismatches": mismatches,
    }


def run_experiment() -> dict:
    def enc_b64_json(obj: Any) -> str:
        raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        return base64.urlsafe_b64encode(raw).decode("ascii")

    def dec_b64_json(token: str) -> Any:
        raw = base64.urlsafe_b64decode(token.encode("ascii"))
        return json.loads(raw.decode("utf-8"))

    payloads: list[Any] = [
        {},
        {"k": [1, 2.5, True, None]},
        {"text": "hello-world", "symbols": "a+b/c=d"},
        {"nested": {"items": []}},
    ]
    clean = verify_roundtrip(enc_b64_json, dec_b64_json, payloads)
    lossy = verify_roundtrip(lambda x: str(int(x)), lambda s: int(s), [1.0, 2.5, -3.7])
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"json_payloads": len(payloads), "lossy_samples": 3},
        metrics={
            "b64_json_lossless": clean["lossless"],
            "b64_json_passed": clean["passed"],
            "lossy_lossless": lossy["lossless"],
            "lossy_mismatches": len(lossy["mismatches"]),
        },
        observations=[
            f"Base64-JSON codec passed {clean['passed']}/{clean['tested']} lossless round-trips.",
            f"Truncating float codec flagged {len(lossy['mismatches'])} mismatches immediately.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
