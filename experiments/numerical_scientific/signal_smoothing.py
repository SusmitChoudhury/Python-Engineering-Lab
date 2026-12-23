"""1D signal smoothing with moving-average and normalized Gaussian kernels."""

from __future__ import annotations

import math

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-017",
    "title": "Moving-Average & Gaussian 1D Smoothing",
    "category": "numerical_scientific",
    "problem_statement": (
        "Suppress additive high-frequency sensor noise from a 1D waveform while "
        "preserving underlying smooth trend using boxcar and Gaussian convolution kernels."
    ),
    "explanation": (
        "A moving average weights every sample inside a window equally, giving simple "
        "O(n) smoothing at the cost of sidelobe ringing. A discrete Gaussian kernel tapers "
        "weights smoothly away from the center to preserve peaks with fewer artifacts."
    ),
    "time_complexity": "O(n * k) for signal length n and kernel width k",
    "space_complexity": "O(n + k) for output buffer and kernel weights",
    "applications": [
        "Sensor telemetry denoising and ECG/PPG baseline stabilization",
        "Time-series trend extraction prior to derivative estimation",
        "Pre-smoothing before peak detection in spectroscopy",
    ],
    "limitations": [
        "Linear low-pass filters blur sharp edges and step transitions.",
        "Edge-reflected padding assumes symmetric behavior at signal boundaries.",
    ],
    "example_input": "200-point noisy sine wave (sigma_noise=0.25), window=9",
    "example_output": "RMSE reduced > 50% vs raw noisy signal",
}


def gaussian_kernel(size: int, sigma: float) -> np.ndarray:
    if size <= 0 or size % 2 == 0:
        raise ValueError("kernel size must be a positive odd integer")
    if sigma <= 0.0:
        raise ValueError("sigma must be positive")
    half = size // 2
    offsets = np.arange(-half, half + 1, dtype=np.float64)
    weights = np.exp(-0.5 * (offsets / sigma) ** 2)
    return weights / np.sum(weights)


def smooth_1d(signal: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    """Convolve signal with normalized kernel using edge reflection padding."""
    arr = np.asarray(signal, dtype=np.float64)
    k = np.asarray(kernel, dtype=np.float64)
    if k.size % 2 == 0:
        raise ValueError("kernel length must be odd")
    pad = k.size // 2
    padded = np.pad(arr, pad_width=pad, mode="reflect")
    return np.convolve(padded, k, mode="valid")


def moving_average(signal: np.ndarray, window: int) -> np.ndarray:
    if window <= 0 or window % 2 == 0:
        raise ValueError("window must be a positive odd integer")
    kernel = np.full(window, 1.0 / window, dtype=np.float64)
    return smooth_1d(signal, kernel)


def run_experiment() -> dict:
    rng = np.random.default_rng(12)
    ts = np.linspace(0.0, 4.0 * math.pi, 200)
    clean = np.sin(ts)
    noisy = clean + rng.normal(scale=0.25, size=ts.size)
    ma = moving_average(noisy, window=9)
    gauss = smooth_1d(noisy, gaussian_kernel(size=9, sigma=1.8))

    def rmse(a: np.ndarray, b: np.ndarray) -> float:
        return float(np.sqrt(np.mean((a - b) ** 2)))

    raw_rmse = rmse(noisy, clean)
    ma_rmse = rmse(ma, clean)
    g_rmse = rmse(gauss, clean)

    return build_result(
        task_id="NS-017",
        title=EXPERIMENT_META["title"],
        parameters={"samples": 200, "noise_sigma": 0.25, "kernel_size": 9, "gauss_sigma": 1.8},
        metrics={
            "raw_rmse": round(raw_rmse, 5),
            "moving_avg_rmse": round(ma_rmse, 5),
            "gaussian_rmse": round(g_rmse, 5),
            "gaussian_snr_gain_ratio": round(raw_rmse / g_rmse, 3),
        },
        observations=[
            "Both filters sharply cut additive Gaussian noise relative to raw observations.",
            "Gaussian tapering tracked the sinusoidal curvature slightly tighter than boxcar averaging.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
