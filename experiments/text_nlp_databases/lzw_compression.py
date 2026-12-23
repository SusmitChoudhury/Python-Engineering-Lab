"""Lempel-Ziv-Welch (LZW) adaptive dictionary compression and exact decoder."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TN-020",
    "title": "LZW Compression",
    "category": "text_nlp_databases",
    "problem_statement": (
        "Compress byte strings into integer dictionary codes using LZW adaptive phrase "
        "building and decode them losslessly without transmitting the dictionary."
    ),
    "explanation": (
        "Both encoder and decoder seed their tables with single bytes 0..255 and add new "
        "phrases identically in lockstep. Handling the classic KwKwK edge case (code == "
        "next_code) ensures exact decoding even on repeating overlapping patterns."
    ),
    "time_complexity": "O(N) average hash-table operations",
    "space_complexity": "O(D) dictionary entries",
    "applications": [
        "Classic GIF, TIFF, and Unix compress formats",
        "Lossless compression of repetitive ASCII/protocol text",
        "Teaching adaptive dictionary reconstruction",
    ],
    "limitations": [
        "Unbounded dictionary growth requires reset or cap in streaming engines.",
        "Python int codes overstate compressed size unless bit-packed.",
    ],
    "example_input": "Repetitive phrase text 'TOBEORNOTTOBEORTOBEORNOT...'",
    "example_output": "Token count reduction and exact round-trip verification",
}


def lzw_encode(data: bytes) -> list[int]:
    """Compress bytes into LZW integer codes starting from a 256-byte table."""
    if not data:
        return []
    table: dict[bytes, int] = {bytes([i]): i for i in range(256)}
    next_code = 256
    w = bytes([data[0]])
    codes: list[int] = []
    for byte in data[1:]:
        wc = w + bytes([byte])
        if wc in table:
            w = wc
        else:
            codes.append(table[w])
            table[wc] = next_code
            next_code += 1
            w = bytes([byte])
    codes.append(table[w])
    return codes


def lzw_decode(codes: list[int]) -> bytes:
    """Decompress LZW integer codes handling the KwKwK self-referential case."""
    if not codes:
        return b""
    table: dict[int, bytes] = {i: bytes([i]) for i in range(256)}
    next_code = 256
    w = table[codes[0]]
    out = bytearray(w)
    for code in codes[1:]:
        if code in table:
            entry = table[code]
        elif code == next_code:
            entry = w + w[:1]
        else:
            raise ValueError(f"invalid LZW code: {code}")
        out.extend(entry)
        table[next_code] = w + entry[:1]
        next_code += 1
        w = entry
    return bytes(out)


def run_experiment() -> dict:
    sample = b"TOBEORNOTTOBEORTOBEORNOT" * 4
    codes = lzw_encode(sample)
    restored = lzw_decode(codes)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"input_bytes": len(sample)},
        metrics={
            "code_count": len(codes),
            "symbol_ratio": round(len(sample) / len(codes), 2),
            "lossless": restored == sample,
        },
        observations=[
            f"LZW encoded {len(sample)} bytes into {len(codes)} dictionary codes ({len(sample) / len(codes):.2f}x).",
            "Decoder handled repeating phrase boundaries identically with zero side-channel table.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
