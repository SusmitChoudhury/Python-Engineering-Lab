"""Direct versus FFT-accelerated 1D linear convolution."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-018",
    "title": "Direct vs FFT 1D Convolution",
    "category": "numerical_scientific",
    "problem_statement": (
        "Compute the full linear convolution of two finite 1D sequences directly and "
        "via the Convolution Theorem using zero-padded FFTs, verifying exact agreement."
    ),
    "explanation": (
        "Direct convolution sums lagged products in O(n * m) time. Zero-padding both "
        "sequences to length L >= n + m - 1 turns circular DFT multiplication into "
        "exact linear convolution in O(L log L) time."
    ),
    "time_complexity": "Direct O(n * m); FFT O((n + m) log(n + m))",
    "space_complexity": "O(n + m) padded frequency arrays",
    "applications": [
        "Audio impulse-response reverb and FIR filtering of long recordings",
        "Fast multiplication of large polynomials and multi-precision integers",
        "Matched filtering and cross-correlation in radar/sonar",
    ],
    "limitations": [
        "Direct loops outperform FFT for very short kernels (typically m < 32).",
        "Insufficient zero-padding introduces circular wrap-around aliasing.",
    ],
    "example_input": "signal len=128, kernel len=25",
    "example_output": "||direct - fft||_inf < 1e-12, length=152",
}


def convolve_direct(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    x = np.asarray(a, dtype=np.float64)
    y = np.asarray(b, dtype=np.float64)
    out = np.zeros(x.size + y.size - 1, dtype=np.float64)
    for i in range(x.size):
        out[i : i + y.size] += x[i] * y
    return out


def convolve_fft(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    x = np.asarray(a, dtype=np.float64)
    y = np.asarray(b, dtype=np.float64)
    full_len = x.size + y.size - 1
    fft_len = 1 << (full_len - 1).bit_length()
    spec = np.fft.rfft(x, n=fft_len) * np.fft.rfft(y, n=fft_len)
    return np.fft.irfft(spec, n=fft_len)[:full_len]


def run_experiment() -> dict:
    rng = np.random.default_rng(5)
    sig = rng.normal(size=128)
    kern = rng.normal(size=25)
    c_dir = convolve_direct(sig, kern)
    c_fft = convolve_fft(sig, kern)
    c_np = np.convolve(sig, kern, mode="full")

    return build_result(
        task_id="NS-018",
        title=EXPERIMENT_META["title"],
        parameters={"signal_len": sig.size, "kernel_len": kern.size},
        metrics={
            "output_length": int(c_dir.size),
            "fft_len_padded": 1 << (c_dir.size - 1).bit_length(),
            "max_diff_direct_vs_fft": float(np.max(np.abs(c_dir - c_fft))),
            "max_diff_fft_vs_numpy": float(np.max(np.abs(c_fft - c_np))),
        },
        observations=[
            "Power-of-two zero-padding avoided circular aliasing and matched direct convolution.",
            "Real-valued rfft/irfft exploited Hermitian symmetry to cut frequency work in half.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
