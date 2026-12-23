"""Fixed-capacity byte ring buffer supporting contiguous slice wrap-around I/O."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DS-021",
    "title": "Typed Byte Ring Buffer",
    "category": "data_structures",
    "problem_statement": (
        "Stream variable-sized byte chunks between producer and consumer with bounded memory, "
        "zero heap allocations per write, and clean wrap-around handling."
    ),
    "explanation": (
        "A preallocated bytearray tracks read_pos, write_pos, and used byte count. Writes and "
        "reads split across at most two contiguous memcpy-style slice copies when crossing the "
        "end of the backing array, avoiding per-byte Python loops."
    ),
    "time_complexity": "write O(k), read O(k), peek O(k) for k bytes; len/free O(1)",
    "space_complexity": "O(capacity) fixed bytearray",
    "applications": [
        "Network socket and serial frame buffering",
        "Audio/telemetry producer-consumer FIFOs",
        "Log batching before disk flush",
    ],
    "limitations": [
        "Single-threaded unless synchronized externally.",
        "Fixed capacity rejects writes larger than free space without overwrite mode.",
    ],
    "example_input": "capacity=8; write b'abcde'; read 3; write b'fghij'; read 7",
    "example_output": "b'defghij'",
}


class ByteRingBuffer:
    """Zero-allocation circular FIFO buffer over a fixed bytearray."""

    def __init__(self, capacity: int) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self._buf = bytearray(capacity)
        self._cap = capacity
        self._read = 0
        self._write = 0
        self._used = 0

    @property
    def capacity(self) -> int:
        return self._cap

    @property
    def free_space(self) -> int:
        return self._cap - self._used

    def write(self, data: bytes | bytearray | memoryview) -> int:
        view = memoryview(data)
        n = len(view)
        if n > self.free_space:
            raise BufferError(f"cannot write {n} bytes; only {self.free_space} free")
        first = min(n, self._cap - self._write)
        self._buf[self._write : self._write + first] = view[:first]
        second = n - first
        if second:
            self._buf[0:second] = view[first:]
        self._write = (self._write + n) % self._cap
        self._used += n
        return n

    def peek(self, count: int | None = None) -> bytes:
        take = self._used if count is None else min(count, self._used)
        if take < 0:
            raise ValueError("count must be non-negative")
        first = min(take, self._cap - self._read)
        out = bytes(self._buf[self._read : self._read + first])
        second = take - first
        if second:
            out += bytes(self._buf[0:second])
        return out

    def read(self, count: int | None = None) -> bytes:
        data = self.peek(count)
        n = len(data)
        self._read = (self._read + n) % self._cap
        self._used -= n
        return data

    def clear(self) -> None:
        self._read = 0
        self._write = 0
        self._used = 0

    def __len__(self) -> int:
        return self._used


def run_experiment() -> dict:
    rb = ByteRingBuffer(capacity=8)
    rb.write(b"abcde")
    first = rb.read(3)
    rb.write(b"fghij")
    peeked = rb.peek(4)
    rest = rb.read()
    return build_result(
        task_id="DS-021",
        title=str(EXPERIMENT_META["title"]),
        parameters={"capacity": rb.capacity},
        metrics={
            "first_chunk": first.decode("ascii"),
            "peeked_4": peeked.decode("ascii"),
            "wrapped_chunk": rest.decode("ascii"),
            "remaining_bytes": len(rb),
        },
        observations=[
            "Wrapped write 'fghij' split cleanly into two contiguous slice copies across index 8.",
            "Peek inspected unread bytes without advancing read_pos.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
