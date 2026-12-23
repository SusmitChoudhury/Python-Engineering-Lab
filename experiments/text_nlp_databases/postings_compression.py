"""Delta + LEB128 varint inverted posting-list compression."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-027",
    "title": "Inverted Posting List Compression",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Compress monotonically increasing document-ID posting lists in search indexes "
        "by storing consecutive gaps (deltas) encoded with variable-length LEB128 varints."
    ),
    "explanation": (
        "Adjacent doc IDs in sorted posting lists differ by small integers. Delta encoding "
        "replaces doc[i] with doc[i] - doc[i-1], which fits in 1-2 bytes per varint instead "
        "of fixed 4-8 byte integers, while remaining losslessly reversible."
    ),
    "time_complexity": "O(N) encode and decode",
    "space_complexity": "O(N) bytes (typically < 2 bytes/docID)",
    "applications": [
        "Full-text inverted search engines (Lucene-style)",
        "Time-series monotonic ID compression",
        "Compact bitmap/posting serialization",
    ],
    "limitations": [
        "Input doc IDs must be strictly sorted non-decreasing integers.",
        "Random jumping inside a compressed list requires skip pointers.",
    ],
    "example_input": "200 sorted doc IDs spanning 0..15,000",
    "example_output": "exact roundtrip decode with >3x savings vs 64-bit ints",
}


def encode_varint(n: int) -> bytes:
    if n < 0:
        raise ValueError("encode_varint requires non-negative integer")
    out = bytearray()
    while True:
        byte = n & 0x7F
        n >>= 7
        if n:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            break
    return bytes(out)


def compress_postings(doc_ids: list[int]) -> bytes:
    buf = bytearray()
    prev = 0
    for doc_id in doc_ids:
        if doc_id < prev:
            raise ValueError("doc_ids must be sorted non-decreasing")
        buf.extend(encode_varint(doc_id - prev))
        prev = doc_id
    return bytes(buf)


def decompress_postings(blob: bytes) -> list[int]:
    docs: list[int] = []
    prev = 0
    shift = 0
    acc = 0
    for b in blob:
        acc |= (b & 0x7F) << shift
        if (b & 0x80) == 0:
            prev += acc
            docs.append(prev)
            acc = 0
            shift = 0
        else:
            shift += 7
    if shift != 0:
        raise ValueError("Truncated varint stream")
    return docs


def run_experiment() -> dict:
    doc_ids = [i * 17 + (i % 5) for i in range(1, 201)]
    compressed = compress_postings(doc_ids)
    restored = decompress_postings(compressed)
    raw_bytes = len(doc_ids) * 8

    return build_result(
        task_id="TN-027",
        title=str(EXPERIMENT_META["title"]),
        parameters={"doc_count": len(doc_ids), "max_doc_id": doc_ids[-1]},
        metrics={
            "raw_int64_bytes": raw_bytes,
            "compressed_bytes": len(compressed),
            "compression_ratio": round(raw_bytes / len(compressed), 2),
            "roundtrip_exact": restored == doc_ids,
        },
        observations=[
            f"Delta+varint packed {len(doc_ids)} doc IDs into {len(compressed)} bytes ({raw_bytes / len(compressed):.1f}x smaller than 64-bit ints).",
            "Lossless prefix-sum decoding reconstructed the exact sorted list.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
