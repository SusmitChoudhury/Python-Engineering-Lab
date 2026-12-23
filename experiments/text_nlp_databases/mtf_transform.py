"""Move-to-Front (MTF) symbol transform with exact inverse."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-019",
    "title": "MTF Transform",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Encode a byte sequence into small integer indices using a dynamically reordered "
        "Move-to-Front alphabet table and invert it losslessly."
    ),
    "explanation": (
        "When symbols exhibit temporal locality (especially after BWT), recently seen "
        "symbols sit near index 0. Emitting each byte's current index and moving it to the "
        "front transforms repeated runs into zeros and small integers ideal for entropy coding."
    ),
    "time_complexity": "O(N * |A|) list scan over 256-byte alphabet",
    "space_complexity": "O(N + |A|)",
    "applications": [
        "Middle stage of bzip2 compression (BWT -> MTF -> Huffman)",
        "Converting skewed symbol streams into zero-heavy integer sequences",
        "Teaching adaptive dictionary coding concepts",
    ],
    "limitations": [
        "Without prior BWT clustering, general text shows modest locality gains.",
        "Linear list search is slower than Fenwick trees for huge alphabets.",
    ],
    "example_input": "Clustered string 'aaaaabbbbccccbbaaaa'",
    "example_output": "Zero-heavy MTF index list and lossless round-trip check",
}


def mtf_encode(data: bytes) -> list[int]:
    """Encode raw bytes using a 256-entry Move-to-Front list."""
    alphabet = list(range(256))
    indices: list[int] = []
    for byte in data:
        idx = alphabet.index(byte)
        indices.append(idx)
        if idx != 0:
            alphabet.pop(idx)
            alphabet.insert(0, byte)
    return indices


def mtf_decode(indices: list[int]) -> bytes:
    """Invert MTF index stream back to exact bytes."""
    alphabet = list(range(256))
    out = bytearray()
    for idx in indices:
        byte = alphabet[idx]
        out.append(byte)
        if idx != 0:
            alphabet.pop(idx)
            alphabet.insert(0, byte)
    return bytes(out)


def run_experiment() -> dict:
    sample = b"aaaaaabbbbbccccddddbbbbaaaaeeee"
    encoded = mtf_encode(sample)
    decoded = mtf_decode(encoded)
    zeros = sum(1 for v in encoded if v == 0)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"input_bytes": len(sample)},
        metrics={
            "zero_count": zeros,
            "zero_fraction": round(zeros / len(encoded), 4),
            "avg_index": round(sum(encoded) / len(encoded), 2),
            "lossless": decoded == sample,
        },
        observations=[
            f"{zeros}/{len(encoded)} encoded MTF values collapsed directly to 0.",
            "Exact byte-for-byte round-trip verified with symmetric table updates.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
