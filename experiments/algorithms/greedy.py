"""Greedy algorithms: interval scheduling, Huffman coding, and fractional knapsack."""

from __future__ import annotations

import heapq
from collections import Counter
from dataclasses import dataclass, field

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-005",
    "title": "Greedy Optimization Algorithms",
    "category": "algorithms",
    "problem_statement": (
        "Solve optimization problems with proven greedy-choice properties: maximum "
        "non-overlapping intervals, optimal prefix-free Huffman encoding, and fractional knapsack."
    ),
    "explanation": (
        "Sorting intervals by earliest finish time maximizes remaining schedule slack. "
        "Huffman coding merges lowest-frequency symbols via a min-heap to minimize expected "
        "bit length per character. Fractional knapsack takes items ordered by value-to-weight ratio."
    ),
    "time_complexity": "interval scheduling O(n log n); Huffman O(k log k + n)",
    "space_complexity": "O(n) for codes/output, O(k) for alphabet heap",
    "applications": [
        "Meeting room / job scheduler maximization",
        "Lossless compression (DEFLATE, JPEG entropy stage)",
        "Network bandwidth allocation",
    ],
    "limitations": [
        "Greedy choices fail on 0/1 knapsack and general weighted interval scheduling.",
        "Huffman codes require transmitting the code tree or frequency table alongside payloads.",
    ],
    "example_input": "6 intervals; text='python engineering lab benchmark'",
    "example_output": "max_intervals=4; huffman compression ratio > 1.5x vs 8-bit ASCII",
}


def select_max_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Earliest-finish-time greedy selection of non-overlapping [start, end] intervals."""
    ordered = sorted(intervals, key=lambda iv: (iv[1], iv[0]))
    selected: list[tuple[int, int]] = []
    last_end = float("-inf")
    for start, end in ordered:
        if start >= last_end:
            selected.append((start, end))
            last_end = end
    return selected


def fractional_knapsack(weights: list[float], values: list[float], capacity: float) -> float:
    if len(weights) != len(values):
        raise ValueError("weights and values must match length")
    items = sorted(
        zip(weights, values, strict=False),
        key=lambda item: (item[1] / item[0]) if item[0] > 0 else float("inf"),
        reverse=True,
    )
    remaining = capacity
    total_value = 0.0
    for w, v in items:
        if remaining <= 0:
            break
        take = min(w, remaining)
        total_value += take * (v / w) if w > 0 else v
        remaining -= take
    return round(total_value, 4)


@dataclass(order=True)
class _HuffmanNode:
    freq: int
    seq: int
    char: str | None = field(default=None, compare=False)
    left: _HuffmanNode | None = field(default=None, compare=False)
    right: _HuffmanNode | None = field(default=None, compare=False)


def build_huffman_codes(text: str) -> dict[str, str]:
    if not text:
        return {}
    counts = Counter(text)
    if len(counts) == 1:
        only_char = next(iter(counts))
        return {only_char: "0"}
    heap: list[_HuffmanNode] = []
    seq = 0
    for ch, freq in sorted(counts.items()):
        heapq.heappush(heap, _HuffmanNode(freq=freq, seq=seq, char=ch))
        seq += 1
    while len(heap) > 1:
        left = heapq.heappop(heap)
        right = heapq.heappop(heap)
        heapq.heappush(heap, _HuffmanNode(freq=left.freq + right.freq, seq=seq, left=left, right=right))
        seq += 1

    codes: dict[str, str] = {}

    def _walk(node: _HuffmanNode | None, prefix: str) -> None:
        if node is None:
            return
        if node.char is not None:
            codes[node.char] = prefix
            return
        _walk(node.left, prefix + "0")
        _walk(node.right, prefix + "1")

    _walk(heap[0], "")
    return codes


def huffman_encode(text: str) -> tuple[str, dict[str, str]]:
    codes = build_huffman_codes(text)
    return "".join(codes[ch] for ch in text), codes


def huffman_decode(bits: str, codes: dict[str, str]) -> str:
    inv = {v: k for k, v in codes.items()}
    out: list[str] = []
    buf = ""
    for bit in bits:
        buf += bit
        if buf in inv:
            out.append(inv[buf])
            buf = ""
    if buf:
        raise ValueError("Invalid trailing bits in Huffman stream")
    return "".join(out)


def run_experiment() -> dict:
    intervals = [(0, 6), (1, 4), (3, 5), (5, 7), (5, 9), (8, 11), (10, 14)]
    chosen = select_max_intervals(intervals)
    sample = "python engineering lab autonomous benchmark and report engine"
    encoded, codes = huffman_encode(sample)
    roundtrip_ok = huffman_decode(encoded, codes) == sample
    raw_bits = len(sample) * 8

    return build_result(
        task_id="AL-005",
        title=EXPERIMENT_META["title"],
        parameters={"interval_count": len(intervals), "sample_chars": len(sample)},
        metrics={
            "max_non_overlapping": len(chosen),
            "fractional_knapsack_value": fractional_knapsack([10, 20, 30], [60, 100, 120], 50),
            "raw_ascii_bits": raw_bits,
            "huffman_encoded_bits": len(encoded),
            "compression_ratio": round(raw_bits / len(encoded), 2),
            "roundtrip_exact": roundtrip_ok,
        },
        observations=[
            f"Huffman prefix coding compressed {raw_bits} ASCII bits down to {len(encoded)} bits losslessly.",
            f"Earliest-finish-time greedy selected {len(chosen)} non-overlapping intervals from {len(intervals)}.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
