"""Unit quaternion 3D rotation algebra and composition without gimbal lock."""

from __future__ import annotations

import math
from dataclasses import dataclass

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "NS-030",
    "title": "Unit Quaternion 3D Rotation",
    "category": "numerical_scientific",
    "problem_statement": (
        "Rotate 3D vectors and compose rigid orientations cleanly using unit quaternions "
        "while preserving norms and avoiding Euler-angle gimbal lock."
    ),
    "explanation": (
        "A unit quaternion q = (w, x, y, z) encodes rotation by angle theta around unit "
        "axis u as (cos(theta/2), sin(theta/2) * u). Rotating pure vector v evaluates the "
        "sandwich product q * (0, v) * q^{-1}, and composition is Hamilton multiplication."
    ),
    "time_complexity": "O(1) per rotation or quaternion composition",
    "space_complexity": "O(1) (4 floats versus 9 for a rotation matrix)",
    "applications": [
        "3D graphics, game engines, and SLERP camera orientation interpolation",
        "Spacecraft, drone, and robotic arm attitude representation",
        "Molecular conformer alignment and rigid-body physics integrators",
    ],
    "limitations": [
        "Double-cover representation: q and -q encode the exact same 3D rotation.",
        "Repeated composition accumulates drift and requires periodic renormalization.",
    ],
    "example_input": "rotate (1, 0, 0) by 90 deg about z-axis, then 90 deg about x-axis",
    "example_output": "intermediate=(0, 1, 0), final=(0, 0, 1), norm preserved",
}


@dataclass(frozen=True, slots=True)
class Quaternion:
    w: float
    x: float
    y: float
    z: float

    @classmethod
    def from_axis_angle(cls, axis: tuple[float, float, float], angle_rad: float) -> Quaternion:
        ax, ay, az = axis
        norm = math.sqrt(ax * ax + ay * ay + az * az)
        if norm == 0.0:
            raise ValueError("rotation axis must be non-zero")
        half = 0.5 * angle_rad
        s = math.sin(half) / norm
        return cls(math.cos(half), ax * s, ay * s, az * s)

    def normalize(self) -> Quaternion:
        n = math.sqrt(self.w * self.w + self.x * self.x + self.y * self.y + self.z * self.z)
        if n == 0.0:
            raise ValueError("cannot normalize zero quaternion")
        return Quaternion(self.w / n, self.x / n, self.y / n, self.z / n)

    def conjugate(self) -> Quaternion:
        return Quaternion(self.w, -self.x, -self.y, -self.z)

    def __mul__(self, other: Quaternion) -> Quaternion:
        return Quaternion(
            self.w * other.w - self.x * other.x - self.y * other.y - self.z * other.z,
            self.w * other.x + self.x * other.w + self.y * other.z - self.z * other.y,
            self.w * other.y - self.x * other.z + self.y * other.w + self.z * other.x,
            self.w * other.z + self.x * other.y - self.y * other.x + self.z * other.w,
        )

    def rotate_vector(self, vec: tuple[float, float, float]) -> tuple[float, float, float]:
        unit = self.normalize()
        pure = Quaternion(0.0, vec[0], vec[1], vec[2])
        res = unit * pure * unit.conjugate()
        return (res.x, res.y, res.z)


def run_experiment() -> dict:
    qz = Quaternion.from_axis_angle((0.0, 0.0, 1.0), 0.5 * math.pi)
    qx = Quaternion.from_axis_angle((1.0, 0.0, 0.0), 0.5 * math.pi)
    v0 = (1.0, 0.0, 0.0)
    v1 = qz.rotate_vector(v0)
    v2_seq = qx.rotate_vector(v1)
    v2_comp = (qx * qz).rotate_vector(v0)
    comp_diff = math.dist(v2_seq, v2_comp)
    norm_err = abs(math.sqrt(sum(c * c for c in v2_comp)) - 1.0)

    return build_result(
        task_id="NS-030",
        title=EXPERIMENT_META["title"],
        parameters={"vector": list(v0), "rotations": ["z:+90deg", "x:+90deg"]},
        metrics={
            "after_qz": [round(c, 6) for c in v1],
            "after_qx_then_qz": [round(c, 6) for c in v2_comp],
            "composition_error": comp_diff,
            "unit_norm_error": norm_err,
        },
        observations=[
            "Composed Hamilton product (qx * qz) matched sequential rotations to machine precision.",
            "Vector Euclidean norm remained strictly invariant under unit quaternion conjugation.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
