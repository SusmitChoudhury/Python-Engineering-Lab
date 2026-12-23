"""CRC32, Adler32, and Fletcher-16 integrity checksum suite."""

from __future__ import annotations

import zlib
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-016",
    "title": "Packet Checksum Suite",
    "category": "systems_networking",
    "problem_statement": (
        "Compute and compare CRC32, Adler32, and Fletcher-16 error-detecting checksums "
        "over byte payloads and measure sensitivity to single-bit and burst corruptions."
    ),
    "explanation": (
        "CRC32 uses polynomial division (via stdlib zlib.crc32) for strong burst-error "
        "detection. Adler32 maintains rolling sums modulo 65521 for fast zlib streams. "
        "Fletcher-16 tracks dual 8-bit sums modulo 255 for compact 16-bit packet headers."
    ),
    "time_complexity": "O(n) over input byte length",
    "space_complexity": "O(1) auxiliary space",
    "applications": [
        "Transport and link-layer frame corruption checks",
        "Compressed archive and log chunk validation",
        "Embedded telemetry packet sanity checks",
    ],
    "limitations": [
        "Non-cryptographic checksums provide zero protection against intentional tampering.",
        "Fletcher-16 has a small 16-bit output space (65536 values).",
    ],
    "example_input": "payload=b'network-packet-001'",
    "example_output": "crc32, adler32, and fletcher16 integer digests detecting bit flips",
}


def crc32_checksum(data: bytes) -> int:
    return zlib.crc32(data) & 0xFFFFFFFF


def adler32_checksum(data: bytes) -> int:
    return zlib.adler32(data) & 0xFFFFFFFF


def fletcher16_checksum(data: bytes) -> int:
    sum1 = 0
    sum2 = 0
    for byte in data:
        sum1 = (sum1 + byte) % 255
        sum2 = (sum2 + sum1) % 255
    return (sum2 << 8) | sum1


def run_experiment() -> dict[str, Any]:
    payload = b"frame-42:sensor-temp=21.75C;seq=1092"
    corrupted = bytearray(payload)
    corrupted[10] ^= 0x01
    corrupted_bytes = bytes(corrupted)
    swapped = bytearray(payload)
    swapped[6], swapped[7] = swapped[7], swapped[6]
    swapped_bytes = bytes(swapped)

    base = {
        "crc32": crc32_checksum(payload),
        "adler32": adler32_checksum(payload),
        "fletcher16": fletcher16_checksum(payload),
    }
    bitflip_detected = {
        "crc32": crc32_checksum(corrupted_bytes) != base["crc32"],
        "adler32": adler32_checksum(corrupted_bytes) != base["adler32"],
        "fletcher16": fletcher16_checksum(corrupted_bytes) != base["fletcher16"],
    }
    swap_detected = {
        "crc32": crc32_checksum(swapped_bytes) != base["crc32"],
        "adler32": adler32_checksum(swapped_bytes) != base["adler32"],
        "fletcher16": fletcher16_checksum(swapped_bytes) != base["fletcher16"],
    }
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"payload_bytes": len(payload)},
        metrics={
            "digests_hex": {k: f"0x{v:x}" for k, v in base.items()},
            "bitflip_detected": bitflip_detected,
            "byte_swap_detected": swap_detected,
        },
        observations=[
            "All three checksums detected both a 1-bit flip and an adjacent byte swap.",
            "Dual-sum structure enables Adler32 and Fletcher-16 to catch byte reordering.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
