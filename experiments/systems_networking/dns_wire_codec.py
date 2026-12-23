"""DNS label length-prefix wire format encoder and decoder (RFC 1035)."""

from __future__ import annotations

from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-005",
    "title": "DNS Wire Codec",
    "category": "systems_networking",
    "problem_statement": (
        "Encode domain names into RFC 1035 length-prefixed wire labels and decode them back, "
        "including support for DNS name compression pointers and cycle detection."
    ),
    "explanation": (
        "Each dot-separated label is encoded as a 1-byte length (1-63) followed by ASCII "
        "bytes, ending with a 0x00 root byte. Decoders follow 0xC0 compression pointers "
        "safely while rejecting forward loops, bounds overflows, and oversized names (>253 chars)."
    ),
    "time_complexity": "O(n) over encoded label length",
    "space_complexity": "O(n) for wire buffer and visited pointer set",
    "applications": [
        "UDP DNS stub resolvers and packet inspectors",
        "Binary protocol parsers for network forensics",
        "DNS message size budgeting before EDNS0 truncation",
    ],
    "limitations": [
        "Encodes single domain names without full resource record or IDN Punycode handling.",
        "Compression encoder does not build multi-name suffix tables automatically.",
    ],
    "example_input": "encode_dns_name('api.example.com.')",
    "example_output": "b'\\x03api\\x07example\\x03com\\x00'",
}


def encode_dns_name(domain: str) -> bytes:
    """Encode an ASCII domain name into RFC 1035 length-prefixed labels."""
    cleaned = domain.strip()
    if cleaned in {"", "."}:
        return b"\x00"
    if cleaned.endswith("."):
        cleaned = cleaned[:-1]
    if len(cleaned) > 253:
        raise ValueError("Domain name exceeds 253-character DNS limit")

    out = bytearray()
    for label in cleaned.split("."):
        raw = label.encode("ascii")
        if not 1 <= len(raw) <= 63:
            raise ValueError(f"DNS label length must be 1..63 bytes: {label!r}")
        out.append(len(raw))
        out.extend(raw)
    out.append(0)
    return bytes(out)


def decode_dns_name(packet: bytes, offset: int = 0) -> tuple[str, int]:
    """Decode a DNS wire name (supporting 0xC0 pointers) and return (name, next_offset)."""
    labels: list[str] = []
    pos = offset
    next_offset = -1
    visited: set[int] = set()

    while True:
        if pos >= len(packet):
            raise ValueError("Truncated DNS wire buffer")
        length = packet[pos]
        if length == 0:
            if next_offset == -1:
                next_offset = pos + 1
            break
        if (length & 0xC0) == 0xC0:
            if pos + 1 >= len(packet):
                raise ValueError("Truncated DNS compression pointer")
            pointer = ((length & 0x3F) << 8) | packet[pos + 1]
            if pointer in visited or pointer >= len(packet):
                raise ValueError(f"Invalid or cyclic DNS pointer: {pointer}")
            visited.add(pos)
            visited.add(pointer)
            if next_offset == -1:
                next_offset = pos + 2
            pos = pointer
            continue
        if length > 63 or pos + 1 + length > len(packet):
            raise ValueError(f"Invalid DNS label length {length} at offset {pos}")
        labels.append(packet[pos + 1 : pos + 1 + length].decode("ascii"))
        pos += 1 + length
        if len(".".join(labels)) > 253:
            raise ValueError("Decoded DNS name exceeds 253 characters")

    return (".".join(labels), next_offset)


def run_experiment() -> dict[str, Any]:
    encoded = encode_dns_name("api.example.com.")
    decoded, end_off = decode_dns_name(encoded)
    # Append compressed name "www" pointing to "example.com" at offset 4.
    packet = encoded + b"\x03www\xc0\x04"
    compressed_name, comp_end = decode_dns_name(packet, offset=len(encoded))
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"domain": "api.example.com.", "compressed_alias": "www.example.com"},
        metrics={
            "encoded_hex": encoded.hex(),
            "encoded_bytes": len(encoded),
            "decoded_name": decoded,
            "consumed_bytes": end_off,
            "compressed_decoded": compressed_name,
            "compressed_consumed_bytes": comp_end - len(encoded),
        },
        observations=[
            "Standard wire roundtrip preserved 'api.example.com' in 17 bytes.",
            "Compression pointer 0xC004 decoded 'www.example.com' using only 6 bytes.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
