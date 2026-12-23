"""SI dimensional exponent checker and affine-free unit converter."""

from __future__ import annotations

from dataclasses import dataclass

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-031",
    "title": "SI Dimensional Analysis & Converter",
    "category": "numerical_scientific",
    "problem_statement": (
        "Prevent unit-mismatch bugs in scientific calculations by representing quantities "
        "with explicit SI base exponent tuples and enforcing compatibility at runtime."
    ),
    "explanation": (
        "Each quantity stores a scalar magnitude alongside its 7-element SI exponent "
        "vector (m, kg, s, A, K, mol, cd). Addition and conversion assert equal exponents; "
        "multiplication and division add or subtract exponents algebraically."
    ),
    "time_complexity": "O(1) arithmetic and dimensional checks per operation",
    "space_complexity": "O(1) per quantity (1 float + 7-int tuple)",
    "applications": [
        "Aerospace and scientific simulation pipelines preventing unit-conversion crashes",
        "Symbolic physics formula verification (e.g. verifying F=ma yields Newtons)",
        "Engineering specification validation and automated unit conversion",
    ],
    "limitations": [
        "Linear scale factors only; affine offsets (Celsius/Fahrenheit) need dedicated helpers.",
        "Tracks dimensional exponents without distinguishing torque (N*m) from energy (J).",
    ],
    "example_input": "Quantity(2.5, kg) * Quantity(9.81, m/s^2) converted to kN",
    "example_output": "0.024525 kN, dimensions verified as (1, 1, -2, 0, 0, 0, 0)",
}

# (m, kg, s, A, K, mol, cd)
type Dim = tuple[int, int, int, int, int, int, int]

UNIT_TABLE: dict[str, tuple[float, Dim]] = {
    "m": (1.0, (1, 0, 0, 0, 0, 0, 0)),
    "km": (1000.0, (1, 0, 0, 0, 0, 0, 0)),
    "cm": (0.01, (1, 0, 0, 0, 0, 0, 0)),
    "kg": (1.0, (0, 1, 0, 0, 0, 0, 0)),
    "g": (0.001, (0, 1, 0, 0, 0, 0, 0)),
    "s": (1.0, (0, 0, 1, 0, 0, 0, 0)),
    "min": (60.0, (0, 0, 1, 0, 0, 0, 0)),
    "h": (3600.0, (0, 0, 1, 0, 0, 0, 0)),
    "m/s": (1.0, (1, 0, -1, 0, 0, 0, 0)),
    "km/h": (1000.0 / 3600.0, (1, 0, -1, 0, 0, 0, 0)),
    "m/s2": (1.0, (1, 0, -2, 0, 0, 0, 0)),
    "N": (1.0, (1, 1, -2, 0, 0, 0, 0)),
    "kN": (1000.0, (1, 1, -2, 0, 0, 0, 0)),
    "J": (1.0, (2, 1, -2, 0, 0, 0, 0)),
}


@dataclass(frozen=True, slots=True)
class Quantity:
    si_value: float
    dim: Dim

    @classmethod
    def from_unit(cls, value: float, unit: str) -> Quantity:
        factor, dim = UNIT_TABLE[unit]
        return cls(value * factor, dim)

    def to_unit(self, unit: str) -> float:
        factor, target_dim = UNIT_TABLE[unit]
        if self.dim != target_dim:
            raise ValueError(f"incompatible dimensions: {self.dim} != {target_dim}")
        return self.si_value / factor

    def __add__(self, other: Quantity) -> Quantity:
        if self.dim != other.dim:
            raise ValueError(f"cannot add {self.dim} and {other.dim}")
        return Quantity(self.si_value + other.si_value, self.dim)

    def __mul__(self, other: Quantity) -> Quantity:
        new_dim = tuple(a + b for a, b in zip(self.dim, other.dim, strict=True))
        return Quantity(self.si_value * other.si_value, new_dim)  # type: ignore[arg-type]

    def __truediv__(self, other: Quantity) -> Quantity:
        new_dim = tuple(a - b for a, b in zip(self.dim, other.dim, strict=True))
        return Quantity(self.si_value / other.si_value, new_dim)  # type: ignore[arg-type]


def run_experiment() -> dict:
    mass = Quantity.from_unit(2500.0, "g")
    accel = Quantity.from_unit(9.81, "m/s2")
    force = mass * accel
    energy = force * Quantity.from_unit(120.0, "cm")
    speed = Quantity.from_unit(36.0, "km/h")

    return build_result(
        task_id="NS-031",
        title=EXPERIMENT_META["title"],
        parameters={"mass_g": 2500.0, "accel_m_s2": 9.81, "distance_cm": 120.0},
        metrics={
            "force_N": round(force.to_unit("N"), 6),
            "force_kN": round(force.to_unit("kN"), 6),
            "work_J": round(energy.to_unit("J"), 6),
            "speed_m_s": round(speed.to_unit("m/s"), 6),
            "force_dim": list(force.dim),
        },
        observations=[
            "SI base exponent algebra verified F=m*a has exact force dimensions (1, 1, -2, 0, 0, 0, 0).",
            "Cross-prefix conversions (g, cm, km/h -> N, kN, J, m/s) resolved without magic constants.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
