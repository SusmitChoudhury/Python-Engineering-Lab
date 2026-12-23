"""Unit tests for Numerical & Scientific Computing experiments (NS-001 through NS-031)."""

from __future__ import annotations

import importlib

import numpy as np
import pytest
from experiments.numerical_scientific.bisection_root import bisection_solve
from experiments.numerical_scientific.cholesky_factor import cholesky_decompose, cholesky_solve
from experiments.numerical_scientific.dimensional_units import Quantity
from experiments.numerical_scientific.fft_cooley_tukey import dft_naive, fft_radix2
from experiments.numerical_scientific.gaussian_elimination import gaussian_solve
from experiments.numerical_scientific.lu_decomposition import lu_doolittle, lu_solve
from experiments.numerical_scientific.newton_raphson import newton_solve
from experiments.numerical_scientific.ode_rk4 import rk4_solve
from experiments.numerical_scientific.qr_gram_schmidt import qr_modified_gs
from experiments.numerical_scientific.quadrature_simpson import simpson

NS_MODULES: list[tuple[str, str]] = [
    ("bisection_root", "NS-001"),
    ("newton_raphson", "NS-002"),
    ("secant_method", "NS-003"),
    ("numerical_diff", "NS-004"),
    ("quadrature_simpson", "NS-005"),
    ("adaptive_quadrature", "NS-006"),
    ("ode_rk4", "NS-007"),
    ("gaussian_elimination", "NS-008"),
    ("lu_decomposition", "NS-009"),
    ("cholesky_factor", "NS-010"),
    ("qr_gram_schmidt", "NS-011"),
    ("power_iteration", "NS-012"),
    ("jacobi_solver", "NS-013"),
    ("lagrange_interp", "NS-014"),
    ("cubic_spline", "NS-015"),
    ("fft_cooley_tukey", "NS-016"),
    ("signal_smoothing", "NS-017"),
    ("convolution_1d", "NS-018"),
    ("monte_carlo_pi", "NS-019"),
    ("markov_chain", "NS-020"),
    ("random_walk_stats", "NS-021"),
    ("hypothesis_welch", "NS-022"),
    ("chi_square_gof", "NS-023"),
    ("simplex_2d", "NS-024"),
    ("golden_section_opt", "NS-025"),
    ("adam_optimizer", "NS-026"),
    ("heat_equation_1d", "NS-027"),
    ("kalman_filter_1d", "NS-028"),
    ("holt_exponential", "NS-029"),
    ("quaternion_rotation", "NS-030"),
    ("dimensional_units", "NS-031"),
]


@pytest.mark.parametrize("stem,tid", NS_MODULES, ids=[s for s, _ in NS_MODULES])
def test_numerical_scientific_experiment_runs(stem: str, tid: str) -> None:
    mod = importlib.import_module(f"experiments.numerical_scientific.{stem}")
    res = mod.run_experiment()
    assert res["status"] == "ok"
    assert res["task_id"] == tid
    assert res["metrics"]
    assert res["observations"]
    assert res["limitations"]


def test_root_solvers_and_integrators() -> None:
    root_b, _ = bisection_solve(lambda x: x * x - 2.0, 1.0, 2.0, tol=1e-10)
    root_n, _ = newton_solve(lambda x: x * x - 2.0, lambda x: 2.0 * x, 1.5, tol=1e-12)
    assert root_b == pytest.approx(2.0**0.5, abs=1e-8)
    assert root_n == pytest.approx(2.0**0.5, abs=1e-10)
    assert simpson(lambda x: x**3, 0.0, 2.0, 10) == pytest.approx(4.0, abs=1e-8)
    _, ys = rk4_solve(lambda _t, y: y, 0.0, 1.0, 1.0, 50)
    assert ys[-1] == pytest.approx(np.e, abs=1e-5)


def test_linear_algebra_fft_and_units() -> None:
    a = np.array([[4.0, 2.0], [2.0, 3.0]])
    b = np.array([8.0, 7.0])
    expected = np.linalg.solve(a, b)
    assert np.allclose(gaussian_solve(a, b), expected)
    lower, upper = lu_doolittle(a)
    assert np.allclose(lu_solve(lower, upper, b), expected)
    assert np.allclose(cholesky_solve(cholesky_decompose(a), b), expected)
    q, r = qr_modified_gs(a)
    assert np.allclose(q @ r, a)

    sig = np.array([1.0, 0.0, -1.0, 0.0, 1.0, 0.0, -1.0, 0.0], dtype=complex)
    assert np.allclose(fft_radix2(sig), dft_naive(sig), atol=1e-8)

    speed = Quantity.from_unit(100.0, "m") / Quantity.from_unit(10.0, "s")
    assert speed.si_value == pytest.approx(10.0)
    with pytest.raises(ValueError):
        _ = Quantity.from_unit(1.0, "m") + Quantity.from_unit(1.0, "s")
