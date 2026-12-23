"""Binary length-prefixed TCP stream message framer and deframer."""

from __future__ import annotations

import struct
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-015",
    "title": "Length-Prefix Stream Framer",
    "category": "systems_networking",
    "problem_statement": (
        "Recover exact discrete message boundaries over an arbitrary byte stream where "
        "reads may split a single frame across chunks or coalesce multiple frames together."
    ),
    "explanation": (
        "Each frame prepends a 4-byte unsigned big-endian length header (struct '>I') "
        "before payload bytes. The stateful decoder buffers partial reads, enforces a "
        "configurable max_frame_size against memory-exhaustion attacks, and emits full payloads."
    ),
    "time_complexity": "O(n) amortized across total streamed bytes",
    "space_complexity": "O(max_frame_size) internal buffer",
    "applications": [
        "Custom RPC protocols over TCP sockets",
        "Message broker wire framing (Kafka/PostgreSQL style)",
        "Multiplexed IPC pipes and Unix domain sockets",
    ],
    "limitations": [
        "Provides framing only; no CRC checksum, compression, or encryption header.",
        "Assumes reliable in-order byte delivery (e.g., TCP or local pipe).",
    ],
    "example_input": "frames=[b'alpha', b'beta-payload'], fed in 3-byte chunks",
    "example_output": "decoded=[b'alpha', b'beta-payload']",
}

HEADER = struct.Struct(">I")


def encode_frame(payload: bytes, *, max_frame_size: int = 1_048_576) -> bytes:
    """Prefix payload with a 4-byte big-endian unsigned length header."""
    if len(payload) > max_frame_size:
        raise ValueError(f"Frame payload {len(payload)} exceeds limit {max_frame_size}")
    return HEADER.pack(len(payload)) + payload


class FrameDecoder:
    """Incremental stateful decoder for 4-byte length-prefixed binary frames."""

    def __init__(self, max_frame_size: int = 1_048_576) -> None:
        if max_frame_size <= 0:
            raise ValueError("max_frame_size must be positive")
        self.max_frame_size = max_frame_size
        self._buf = bytearray()

    def feed(self, chunk: bytes) -> list[bytes]:
        self._buf.extend(chunk)
        messages: list[bytes] = []
        while len(self._buf) >= HEADER.size:
            (length,) = HEADER.unpack_from(self._buf, 0)
            if length > self.max_frame_size:
                raise ValueError(f"Incoming frame length {length} exceeds {self.max_frame_size}")
            total = HEADER.size + length
            if len(self._buf) < total:
                break
            messages.append(bytes(self._buf[HEADER.size : total]))
            del self._buf[:total]
        return messages

    @property
    def buffered_bytes(self) -> int:
        return len(self._buf)


def run_experiment() -> dict[str, Any]:
    payloads = [b"ping", b"event:order_created", b"", b"x" * 29]
    stream = b"".join(encode_frame(p) for p in payloads)
    decoder = FrameDecoder(max_frame_size=4096)
    recovered: list[bytes] = []
    chunk_size = 3
    for i in range(0, len(stream), chunk_size):
        recovered.extend(decoder.feed(stream[i : i + chunk_size]))
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"frame_count": len(payloads), "chunk_size": chunk_size},
        metrics={
            "wire_bytes": len(stream),
            "decoded_count": len(recovered),
            "roundtrip_exact": recovered == payloads,
            "trailing_buffered_bytes": decoder.buffered_bytes,
        },
        observations=[
            "3-byte fragmented reads reconstructed all 4 frames including an empty payload.",
            "Zero leftover bytes remained in the decoder buffer after final chunk ingestion.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
