"""1D linear Kalman filter tracking position and velocity from noisy sensors."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-028",
    "title": "1D Kalman Tracking Filter",
    "category": "numerical_scientific",
    "problem_statement": (
        "Estimate hidden 1D position and velocity states from noisy position-only "
        "measurements using the recursive predict-update linear Kalman filter."
    ),
    "explanation": (
        "The filter propagates mean state and covariance through a constant-velocity "
        "transition matrix F, then computes the optimal Kalman gain K that blends the "
        "prediction with each noisy observation proportional to relative uncertainty."
    ),
    "time_complexity": "O(T * d^3) for T steps and state dimension d=2",
    "space_complexity": "O(T * d) trajectory history",
    "applications": [
        "GPS/IMU sensor fusion in autonomous vehicles and drones",
        "Radar/lidar target tracking and velocity smoothing",
        "Latency and throughput state estimation in adaptive controllers",
    ],
    "limitations": [
        "Optimal only under linear Gaussian dynamics and accurately tuned Q, R covariances.",
        "Nonlinear motion requires Extended (EKF) or Unscented (UKF) variants.",
    ],
    "example_input": "80 steps, dt=0.1, constant-velocity target + sigma=1.5 sensor noise",
    "example_output": "filtered position RMSE << raw measurement RMSE",
}


def kalman_track_1d(
    measurements: np.ndarray,
    dt: float = 0.1,
    process_var: float = 0.05,
    meas_var: float = 2.25,
) -> tuple[np.ndarray, np.ndarray]:
    """Return (estimated_states [T, 2], position_variances [T])."""
    z_arr = np.asarray(measurements, dtype=np.float64)
    f_mat = np.array([[1.0, dt], [0.0, 1.0]], dtype=np.float64)
    h_mat = np.array([[1.0, 0.0]], dtype=np.float64)
    q_mat = process_var * np.array(
        [[0.25 * dt**4, 0.5 * dt**3], [0.5 * dt**3, dt**2]], dtype=np.float64
    )
    r_mat = np.array([[meas_var]], dtype=np.float64)
    x = np.array([z_arr[0], 0.0], dtype=np.float64)
    p = np.diag([meas_var, 1.0])
    states = np.zeros((z_arr.size, 2), dtype=np.float64)
    pos_vars = np.zeros(z_arr.size, dtype=np.float64)
    eye = np.eye(2, dtype=np.float64)

    for i, z in enumerate(z_arr):
        if i > 0:
            x = f_mat @ x
            p = f_mat @ p @ f_mat.T + q_mat
        innov = z - float((h_mat @ x)[0])
        s = float((h_mat @ p @ h_mat.T + r_mat)[0, 0])
        k = (p @ h_mat.T) / s
        x = x + (k[:, 0] * innov)
        p = (eye - k @ h_mat) @ p
        states[i] = x
        pos_vars[i] = float(p[0, 0])
    return states, pos_vars


def run_experiment() -> dict:
    rng = np.random.default_rng(28)
    dt, steps = 0.1, 80
    true_pos = np.array([2.0 + 3.5 * i * dt for i in range(steps)])
    noisy_pos = true_pos + rng.normal(scale=1.5, size=steps)
    est, pos_vars = kalman_track_1d(noisy_pos, dt=dt, process_var=0.05, meas_var=2.25)
    raw_rmse = float(np.sqrt(np.mean((noisy_pos - true_pos) ** 2)))
    filt_rmse = float(np.sqrt(np.mean((est[:, 0] - true_pos) ** 2)))

    return build_result(
        task_id="NS-028",
        title=EXPERIMENT_META["title"],
        parameters={"steps": steps, "dt": dt, "sensor_sigma": 1.5, "true_velocity": 3.5},
        metrics={
            "raw_position_rmse": round(raw_rmse, 4),
            "filtered_position_rmse": round(filt_rmse, 4),
            "rmse_reduction_factor": round(raw_rmse / filt_rmse, 3),
            "final_velocity_est": round(float(est[-1, 1]), 4),
            "final_pos_variance": round(float(pos_vars[-1]), 4),
        },
        observations=[
            "Posterior position RMSE dropped sharply below raw sensor noise.",
            "Unobserved velocity state converged smoothly toward the planted 3.5 m/s rate.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
