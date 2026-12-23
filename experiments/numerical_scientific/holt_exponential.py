"""Single (SES) and Holt double exponential smoothing for trended series."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-029",
    "title": "Single & Holt Double Exponential Smoothing",
    "category": "numerical_scientific",
    "problem_statement": (
        "Produce one-step-ahead forecasts on a linearly trended noisy series and "
        "compare single exponential smoothing (SES) bias against Holt's linear trend model."
    ),
    "explanation": (
        "SES maintains a single exponentially weighted level, systematically lagging "
        "behind sustained trends. Holt's method adds a smoothed slope term b_t so "
        "forecasts project level + h * slope forward cleanly in O(1) state per step."
    ),
    "time_complexity": "O(n) streaming pass over n observations",
    "space_complexity": "O(n) if storing full fitted series, O(1) online",
    "applications": [
        "Short-horizon demand, capacity, and cloud-traffic forecasting",
        "Streaming anomaly detection baseline using residual forecast errors",
        "Low-latency telemetry smoothing on embedded hardware",
    ],
    "limitations": [
        "Neither SES nor Holt captures periodic seasonality (use Holt-Winters).",
        "Undamped linear trends can over-extrapolate over long horizons.",
    ],
    "example_input": "40-step linear trend y_t = 10 + 1.5*t + noise",
    "example_output": "holt_rmse << ses_rmse on one-step-ahead predictions",
}


def single_exp_smooth(series: list[float], alpha: float) -> tuple[list[float], float]:
    """Return (one_step_forecasts, final_level)."""
    if not series or not (0.0 < alpha <= 1.0):
        raise ValueError("need non-empty series and 0 < alpha <= 1")
    level = float(series[0])
    preds = [level]
    for y in series[1:]:
        preds.append(level)
        level = alpha * y + (1.0 - alpha) * level
    return preds, level


def holt_double_smooth(
    series: list[float], alpha: float, beta: float
) -> tuple[list[float], float, float]:
    """Return (one_step_forecasts, final_level, final_trend)."""
    if len(series) < 2 or not (0.0 < alpha <= 1.0) or not (0.0 < beta <= 1.0):
        raise ValueError("need >=2 observations and alpha, beta in (0, 1]")
    level = float(series[0])
    trend = float(series[1] - series[0])
    preds = [level]
    for y in series[1:]:
        preds.append(level + trend)
        prev_level = level
        level = alpha * y + (1.0 - alpha) * (level + trend)
        trend = beta * (level - prev_level) + (1.0 - beta) * trend
    return preds, level, trend


def run_experiment() -> dict:
    offsets = [0.4, -0.3, 0.2, -0.5, 0.6, -0.2, 0.1, 0.3]
    series = [10.0 + 1.5 * t + offsets[t % len(offsets)] for t in range(40)]
    ses_preds, _ = single_exp_smooth(series, alpha=0.4)
    holt_preds, h_level, h_trend = holt_double_smooth(series, alpha=0.4, beta=0.3)

    def rmse(actual: list[float], pred: list[float]) -> float:
        sq = [(a - p) ** 2 for a, p in zip(actual[5:], pred[5:], strict=True)]
        return (sum(sq) / len(sq)) ** 0.5

    ses_rmse = rmse(series, ses_preds)
    holt_rmse = rmse(series, holt_preds)

    return build_result(
        task_id="NS-029",
        title=EXPERIMENT_META["title"],
        parameters={"length": len(series), "alpha": 0.4, "beta": 0.3},
        metrics={
            "ses_rmse": round(ses_rmse, 4),
            "holt_rmse": round(holt_rmse, 4),
            "error_reduction_factor": round(ses_rmse / max(holt_rmse, 1e-12), 2),
            "estimated_final_trend": round(h_trend, 4),
            "next_step_forecast": round(h_level + h_trend, 4),
        },
        observations=[
            "SES lagged systematically behind the +1.5/step upward slope.",
            "Holt double smoothing tracked both level and slope accurately in streaming O(1) state.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
