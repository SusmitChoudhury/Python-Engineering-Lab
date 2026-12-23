"""Unsigned LEB128 varint and signed ZigZag integer binary codecs."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-016",
    "title": "Varint Codec",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Encode unsigned integers compactly via LEB128 variable-length bytes and map "
        "signed integers via ZigZag encoding so small magnitudes always occupy 1 byte."
    ),
    "explanation": (
        "Fixed 64-bit integers waste 7 bytes when storing small counts or deltas. LEB128 "
        "stores 7 payload bits per byte with the MSB as a continuation flag. ZigZag maps "
        "0,-1,1,-2,2 -> 0,1,2,3,4 so negative small numbers avoid 10-byte two's complement."
    ),
    "time_complexity": "O(bytes) per integer",
    "space_complexity": "O(1) to O(10) bytes per 64-bit value",
    "applications": [
        "Protobuf and gRPC wire serialization formats",
        "Compressed inverted-index posting list doc-ID deltas",
        "SQLite record headers and column-store integer encoding",
    ],
    "limitations": [
        "Values >= 2^56 require more bytes than fixed 64-bit storage.",
        "Branching per byte reduces SIMD throughput compared to bit-packed frames.",
    ],
    "example_input": "Mixed signed integers [-300, -1, 0, 1, 127, 128, 1_000_000]",
    "example_output": "Encoded byte counts vs fixed 8-byte int64 and lossless round-trip check",
}


def encode_uvarint(value: int) -> bytes:
    """Encode non-negative integer into unsigned LEB128 bytes."""
    if value < 0:
        raise ValueError("uvarint requires non-negative integer")
    out = bytearray()
    while value >= 0x80:
        out.append((value & 0x7F) | 0x80)
        value >>= 7
    out.append(value)
    return bytes(out)


def decode_uvarint(data: bytes, offset: int = 0) -> tuple[int, int]:
    """Decode unsigned LEB128 integer starting at offset; return (value, next_offset)."""
    value = 0
    shift = 0
    pos = offset
    while pos < len(data):
        byte = data[pos]
        pos += 1
        value |= (byte & 0x7F) << shift
        if not (byte & 0x80):
            return value, pos
        shift += 7
    raise ValueError("truncated varint stream")


def zigzag_encode(value: int) -> int:
    """Bijectively map signed integers to non-negative integers with small magnitudes."""
    return (value << 1) if value >= 0 else ((-value << 1) - 1)


def zigzag_decode(encoded: int) -> int:
    """Invert zigzag_encode back to signed integer."""
    if encoded < 0:
        raise ValueError("zigzag input must be non-negative")
    return (encoded >> 1) ^ -(encoded & 1)


def encode_svarint(value: int) -> bytes:
    """Encode signed integer using ZigZag + LEB128."""
    return encode_uvarint(zigzag_encode(value))


def decode_svarint(data: bytes, offset: int = 0) -> tuple[int, int]:
    """Decode signed integer encoded with encode_svarint."""
    raw, next_off = decode_uvarint(data, offset)
    return zigzag_decode(raw), next_off


def run_experiment() -> dict:
    values = [-300, -1, 0, 1, 42, 127, 128, 16384, 1_000_000]
    stream = b"".join(encode_svarint(v) for v in values)
    decoded: list[int] = []
    pos = 0
    while pos < len(stream):
        val, pos = decode_svarint(stream, pos)
        decoded.append(val)
    fixed_bytes = len(values) * 8
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"values": values},
        metrics={
            "fixed_int64_bytes": fixed_bytes,
            "varint_bytes": len(stream),
            "compression_ratio": round(fixed_bytes / len(stream), 2),
            "lossless": decoded == values,
        },
        observations=[
            f"Encoded {len(values)} signed integers in {len(stream)} bytes vs {fixed_bytes} fixed int64 bytes.",
            "ZigZag mapping kept -1 at a single byte while preserving exact round-trip decoding.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
