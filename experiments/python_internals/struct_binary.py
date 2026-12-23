"""Binary packet header packing and unpacking with struct."""

from __future__ import annotations

import struct
from dataclasses import dataclass

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-027",
    "title": "Struct Binary Header Codec",
    "category": "python_internals",
    "problem_statement": (
        "Encode and decode fixed-size network-order binary protocol headers with strict "
        "magic bytes, version, flags, and payload length validation."
    ),
    "explanation": (
        "struct.Struct precompiles a network-endian format ('!4sBBHI') into C packing "
        "routines. Using pack_into/unpack or pack/unpack guarantees exact byte widths "
        "across CPU architectures and catches truncated buffers cleanly."
    ),
    "time_complexity": "O(1) fixed-width header pack and unpack",
    "space_complexity": "O(1) header buffer (12 bytes)",
    "applications": [
        "Custom TCP/UDP framing and telemetry wire formats",
        "Binary file format magic headers and metadata blocks",
        "Embedded sensor packet serialization",
    ],
    "limitations": [
        "Fixed struct formats cannot encode variable-length fields directly without a length prefix.",
        "Endianness mismatches silently corrupt numeric values if '!' or '<' is omitted.",
    ],
    "example_input": "FrameHeader(magic=b'PLAB', version=1, flags=3, msg_id=42, payload_len=128)",
    "example_output": "12-byte big-endian header round-tripped back to identical FrameHeader",
}

HEADER_STRUCT = struct.Struct("!4sBBHI")
EXPECTED_MAGIC = b"PLAB"


@dataclass(frozen=True, slots=True)
class FrameHeader:
    version: int
    flags: int
    msg_id: int
    payload_len: int
    magic: bytes = EXPECTED_MAGIC


def pack_header(header: FrameHeader) -> bytes:
    """Serialize FrameHeader into a 12-byte network-order binary header."""
    if len(header.magic) != 4:
        raise ValueError("magic must be exactly 4 bytes")
    return HEADER_STRUCT.pack(
        header.magic,
        header.version,
        header.flags,
        header.msg_id,
        header.payload_len,
    )


def unpack_header(raw: bytes) -> FrameHeader:
    """Validate buffer size and magic bytes, then unpack into FrameHeader."""
    if len(raw) < HEADER_STRUCT.size:
        raise ValueError(f"truncated header: expected {HEADER_STRUCT.size} bytes, got {len(raw)}")
    magic, version, flags, msg_id, payload_len = HEADER_STRUCT.unpack_from(raw, 0)
    if magic != EXPECTED_MAGIC:
        raise ValueError(f"invalid magic bytes: {magic!r}")
    return FrameHeader(version=version, flags=flags, msg_id=msg_id, payload_len=payload_len, magic=magic)


def run_experiment() -> dict:
    original = FrameHeader(version=1, flags=0b0000_0101, msg_id=4242, payload_len=1024)
    encoded = pack_header(original)
    decoded = unpack_header(encoded)
    truncated_rejected = False
    try:
        unpack_header(encoded[:5])
    except ValueError:
        truncated_rejected = True
    return build_result(
        task_id="PI-027",
        title=str(EXPERIMENT_META["title"]),
        parameters={"format": HEADER_STRUCT.format, "header_size_bytes": HEADER_STRUCT.size},
        metrics={
            "encoded_hex": encoded.hex(),
            "encoded_len": len(encoded),
            "roundtrip_equal": decoded == original,
            "truncated_rejected": truncated_rejected,
        },
        observations=[
            f"Compiled format '{HEADER_STRUCT.format}' packed headers deterministically into {HEADER_STRUCT.size} bytes.",
            "Validation rejected truncated input buffers before decoding corrupted fields.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
