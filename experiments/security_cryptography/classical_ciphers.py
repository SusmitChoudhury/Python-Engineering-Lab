"""Educational classical ciphers: Caesar, Vigenere, and repeating-key XOR."""

from __future__ import annotations

from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SC-005",
    "title": "Classical Ciphers (Educational)",
    "category": "security_cryptography",
    "problem_statement": (
        "Implement Caesar shift, Vigenere polyalphabetic substitution, and repeating-key "
        "XOR byte masking to illustrate symmetric encryption mechanics and reversibility."
    ),
    "explanation": (
        "Caesar shifts ASCII letters modulo 26. Vigenere shifts each letter by the "
        "corresponding repeated keyword letter. Repeating-key XOR applies bitwise XOR "
        "across message bytes with a cycling key, making encrypt and decrypt identical."
    ),
    "time_complexity": "O(n) over plaintext length",
    "space_complexity": "O(n) output buffer",
    "applications": [
        "Introductory cryptography coursework and CTF practice",
        "Demonstrating why key reuse and small keyspaces break easily",
        "Testing roundtrip algebraic involution properties",
    ],
    "limitations": [
        "EDUCATIONAL ONLY - NOT for production cryptography; trivially broken by frequency analysis or crib dragging.",
        "Caesar and Vigenere preserve non-alphabetic punctuation, leaking word boundaries.",
    ],
    "example_input": "caesar('Hello, Lab!', 5); xor_bytes(b'data', b'key')",
    "example_output": "reversible ciphertext strings/bytes for classroom demos",
}


def caesar_shift(text: str, shift: int) -> str:
    out: list[str] = []
    delta = shift % 26
    for ch in text:
        if "a" <= ch <= "z":
            out.append(chr((ord(ch) - 97 + delta) % 26 + 97))
        elif "A" <= ch <= "Z":
            out.append(chr((ord(ch) - 65 + delta) % 26 + 65))
        else:
            out.append(ch)
    return "".join(out)


def vigenere_transform(text: str, key: str, *, decrypt: bool = False) -> str:
    letters = [ord(ch.lower()) - 97 for ch in key if ch.isalpha()]
    if not letters:
        raise ValueError("Vigenere key must contain at least one ASCII letter")
    out: list[str] = []
    k_idx = 0
    for ch in text:
        if "a" <= ch <= "z" or "A" <= ch <= "Z":
            base = 97 if ch.islower() else 65
            shift = -letters[k_idx % len(letters)] if decrypt else letters[k_idx % len(letters)]
            out.append(chr((ord(ch) - base + shift) % 26 + base))
            k_idx += 1
        else:
            out.append(ch)
    return "".join(out)


def xor_repeating_key(data: bytes, key: bytes) -> bytes:
    if not key:
        raise ValueError("XOR key must be non-empty")
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))


def run_experiment() -> dict[str, Any]:
    msg = "Attack at Dawn: Sector 7!"
    c_enc = caesar_shift(msg, 13)
    v_enc = vigenere_transform(msg, "LEMON")
    x_enc = xor_repeating_key(msg.encode("utf-8"), b"k3y")
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"caesar_shift": 13, "vigenere_key": "LEMON", "xor_key": "k3y"},
        metrics={
            "caesar_cipher": c_enc,
            "caesar_roundtrip_ok": caesar_shift(c_enc, -13) == msg,
            "vigenere_cipher": v_enc,
            "vigenere_roundtrip_ok": vigenere_transform(v_enc, "LEMON", decrypt=True) == msg,
            "xor_hex": x_enc.hex(),
            "xor_roundtrip_ok": xor_repeating_key(x_enc, b"k3y").decode("utf-8") == msg,
        },
        observations=[
            "All three classical ciphers inverted cleanly back to the exact plaintext.",
            "Caesar preserved spaces, colons, and digits verbatim, illustrating obvious leakage.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
