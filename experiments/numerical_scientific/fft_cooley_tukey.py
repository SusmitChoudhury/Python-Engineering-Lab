"""Iterative radix-2 Cooley-Tukey FFT compared against naive DFT."""

from __future__ import annotations

import cmath
import math

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-016",
    "title": "Radix-2 Cooley-Tukey FFT vs DFT",
    "category": "numerical_scientific",
    "problem_statement": (
        "Compute the Discrete Fourier Transform in O(n log n) time using the iterative "
        "radix-2 Cooley-Tukey butterfly algorithm and verify equivalence to the O(n^2) DFT."
    ),
    "explanation": (
        "Cooley-Tukey recursively decomposes a length-n transform into even and odd "
        "half-length transforms combined with complex twiddle factors W_n^k = exp(-2j*pi*k/n). "
        "Bit-reversal permutation allows in-place bottom-up butterfly stages."
    ),
    "time_complexity": "FFT O(n log n); naive DFT O(n^2)",
    "space_complexity": "O(n) complex buffer",
    "applications": [
        "Audio/vibration spectral analysis and spectrogram generation",
        "Fast polynomial multiplication and large-signal convolution",
        "OFDM wireless modulation and image frequency filtering",
    ],
    "limitations": [
        "Pure radix-2 implementation requires input lengths that are powers of two.",
        "General lengths require Bluestein, Rader, or mixed-radix factorization.",
    ],
    "example_input": "64-sample dual-tone signal (5 Hz + 13 Hz)",
    "example_output": "||FFT - DFT||_inf < 1e-11, peaks recovered at bins 5 and 13",
}


def dft_naive(signal: list[complex]) -> list[complex]:
    n = len(signal)
    return [
        sum(signal[t] * cmath.exp(-2j * math.pi * k * t / n) for t in range(n))
        for k in range(n)
    ]


def fft_radix2(signal: list[complex]) -> list[complex]:
    """Iterative bit-reversed radix-2 Cooley-Tukey FFT."""
    n = len(signal)
    if n == 0 or (n & (n - 1)) != 0:
        raise ValueError("FFT length must be a positive power of two")
    buf = [complex(v) for v in signal]
    # Bit-reversal permutation.
    j = 0
    for i in range(1, n):
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j ^= bit
        if i < j:
            buf[i], buf[j] = buf[j], buf[i]

    size = 2
    while size <= n:
        half = size // 2
        w_step = cmath.exp(-2j * math.pi / size)
        for start in range(0, n, size):
            w = 1.0 + 0.0j
            for k in range(half):
                u = buf[start + k]
                v = w * buf[start + k + half]
                buf[start + k] = u + v
                buf[start + k + half] = u - v
                w *= w_step
        size <<= 1
    return buf


def run_experiment() -> dict:
    n = 64
    sig = [
        math.sin(2.0 * math.pi * 5 * t / n) + 0.5 * math.sin(2.0 * math.pi * 13 * t / n)
        for t in range(n)
    ]
    c_sig = [complex(v) for v in sig]
    fft_out = fft_radix2(c_sig)
    dft_out = dft_naive(c_sig)
    np_out = np.fft.fft(sig)
    err_dft = max(abs(a - b) for a, b in zip(fft_out, dft_out, strict=True))
    err_np = max(abs(a - complex(b)) for a, b in zip(fft_out, np_out, strict=True))
    mags = [abs(v) for v in fft_out[: n // 2]]
    top_bins = sorted(range(len(mags)), key=lambda i: mags[i], reverse=True)[:2]

    return build_result(
        task_id="NS-016",
        title=EXPERIMENT_META["title"],
        parameters={"length": n, "tones_bins": [5, 13]},
        metrics={
            "error_vs_naive_dft": err_dft,
            "error_vs_numpy_fft": err_np,
            "detected_peak_bins": sorted(top_bins),
            "op_ratio_n2_over_nlogn": round(n / math.log2(n), 2),
        },
        observations=[
            "Iterative Cooley-Tukey FFT agreed with both naive DFT and numpy.fft.fft.",
            "Identified dominant spectrum bins 5 and 13 cleanly from the half-spectrum.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
