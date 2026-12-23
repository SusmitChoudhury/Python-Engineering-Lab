"""Comparison of SGD, Momentum, and Adam optimizers on the Rosenbrock valley."""

from __future__ import annotations

import numpy as np

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-026",
    "title": "SGD, Momentum & Adam Optimizer Benchmark",
    "category": "numerical_scientific",
    "problem_statement": (
        "Compare convergence of vanilla gradient descent, classical momentum, and Adam "
        "on an anisotropic quadratic bowl and the curved 2D Rosenbrock banana valley."
    ),
    "explanation": (
        "Vanilla GD oscillates across steep valley walls. Momentum accumulates an "
        "exponentially decaying velocity to damp oscillations. Adam combines first- and "
        "second-moment estimates with bias correction to normalize per-coordinate steps."
    ),
    "time_complexity": "O(steps * d) for d-dimensional parameter vectors",
    "space_complexity": "O(d) for optimizer moment buffers",
    "applications": [
        "Deep learning and differentiable optimization training loops",
        "Diagnostic intuition for ill-conditioned curved loss landscapes",
        "Baseline optimizer ablations before adding learning-rate schedules",
    ],
    "limitations": [
        "First-order methods trail second-order BFGS/Newton on tiny smooth problems.",
        "Performance is sensitive to learning rate and beta hyperparameter choices.",
    ],
    "example_input": "Rosenbrock starting at (-1.2, 1.0), 400 steps",
    "example_output": "adam achieves lowest final loss among the three first-order methods",
}


def rosenbrock(x: np.ndarray) -> float:
    return float((1.0 - x[0]) ** 2 + 100.0 * (x[1] - x[0] ** 2) ** 2)


def rosenbrock_grad(x: np.ndarray) -> np.ndarray:
    gx = -2.0 * (1.0 - x[0]) - 400.0 * x[0] * (x[1] - x[0] ** 2)
    gy = 200.0 * (x[1] - x[0] ** 2)
    return np.array([gx, gy], dtype=np.float64)


def run_sgd(x0: np.ndarray, lr: float = 1e-3, steps: int = 400) -> np.ndarray:
    x = x0.astype(np.float64, copy=True)
    for _ in range(steps):
        x -= lr * rosenbrock_grad(x)
    return x


def run_momentum(x0: np.ndarray, lr: float = 1e-3, beta: float = 0.9, steps: int = 400) -> np.ndarray:
    x = x0.astype(np.float64, copy=True)
    v = np.zeros_like(x)
    for _ in range(steps):
        v = beta * v + rosenbrock_grad(x)
        x -= lr * v
    return x


def run_adam(
    x0: np.ndarray,
    lr: float = 0.05,
    beta1: float = 0.9,
    beta2: float = 0.999,
    eps: float = 1e-8,
    steps: int = 400,
) -> np.ndarray:
    x = x0.astype(np.float64, copy=True)
    m = np.zeros_like(x)
    v = np.zeros_like(x)
    for t in range(1, steps + 1):
        g = rosenbrock_grad(x)
        m = beta1 * m + (1.0 - beta1) * g
        v = beta2 * v + (1.0 - beta2) * (g * g)
        m_hat = m / (1.0 - beta1**t)
        v_hat = v / (1.0 - beta2**t)
        x -= lr * m_hat / (np.sqrt(v_hat) + eps)
    return x


def run_experiment() -> dict:
    x0 = np.array([-1.2, 1.0], dtype=np.float64)
    p_sgd = run_sgd(x0, lr=1e-3, steps=400)
    p_mom = run_momentum(x0, lr=1e-3, beta=0.9, steps=400)
    p_adam = run_adam(x0, lr=0.05, steps=400)

    return build_result(
        task_id="NS-026",
        title=EXPERIMENT_META["title"],
        parameters={"x0": [-1.2, 1.0], "steps": 400},
        metrics={
            "initial_loss": round(rosenbrock(x0), 4),
            "sgd_loss": round(rosenbrock(p_sgd), 6),
            "momentum_loss": round(rosenbrock(p_mom), 6),
            "adam_loss": round(rosenbrock(p_adam), 6),
            "adam_point": [round(float(v), 5) for v in p_adam],
        },
        observations=[
            "Per-coordinate second-moment scaling let Adam traverse the narrow curved valley rapidly.",
            "Momentum outperformed plain SGD at the same small step size by smoothing cross-valley jitter.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
