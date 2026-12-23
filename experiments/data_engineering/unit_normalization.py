"""Canonical metric, imperial, time, and binary/decimal byte unit converter."""

from __future__ import annotations

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DE-022",
    "title": "Unit Normalization Engine",
    "category": "data_engineering",
    "problem_statement": (
        "Harmonize heterogeneous physical measurements (length, mass, duration, storage "
        "bytes) arriving from multi-region feeds into canonical SI or base units."
    ),
    "explanation": (
        "Maps every unit within a dimension onto a base unit multiplier table (m, kg, s, B), "
        "rejecting cross-dimension conversions (such as bytes to meters) to prevent silent "
        "semantic corruption during ETL ingestion."
    ),
    "time_complexity": "O(1) per scalar lookup, O(n) for batch normalization",
    "space_complexity": "O(1) static unit factor registry",
    "applications": [
        "Cross-region logistics weight and distance ingestion",
        "Cloud billing storage and duration harmonization",
        "Scientific sensor telemetry standardization",
    ],
    "limitations": [
        "Handles linear multiplicative scales only (affine scales like Celsius/Fahrenheit need offsets).",
        "Currency conversion requires dated FX tables rather than static factors.",
    ],
    "example_input": "Mixed km/mi, lb/kg, min/ms, and MiB/GB measurements",
    "example_output": "Exact canonical SI values and dimension-safe conversions",
}

_UNIT_TABLE: dict[str, dict[str, float]] = {
    "length": {"mm": 0.001, "cm": 0.01, "m": 1.0, "km": 1000.0, "in": 0.0254, "ft": 0.3048, "mi": 1609.344},
    "mass": {"mg": 1e-6, "g": 0.001, "kg": 1.0, "t": 1000.0, "oz": 0.028349523125, "lb": 0.45359237},
    "time": {"ns": 1e-9, "us": 1e-6, "ms": 0.001, "s": 1.0, "min": 60.0, "hr": 3600.0, "day": 86400.0},
    "bytes": {
        "B": 1.0,
        "KB": 1000.0,
        "MB": 1e6,
        "GB": 1e9,
        "KiB": 1024.0,
        "MiB": float(1024**2),
        "GiB": float(1024**3),
    },
}

_UNIT_TO_DIM: dict[str, str] = {
    unit: dim for dim, factors in _UNIT_TABLE.items() for unit in factors
}


def convert_unit(value: float, src_unit: str, dst_unit: str) -> float:
    """Convert value from src_unit to dst_unit within the same physical dimension."""
    if src_unit not in _UNIT_TO_DIM:
        raise ValueError(f"Unknown source unit: {src_unit}")
    if dst_unit not in _UNIT_TO_DIM:
        raise ValueError(f"Unknown target unit: {dst_unit}")
    src_dim = _UNIT_TO_DIM[src_unit]
    dst_dim = _UNIT_TO_DIM[dst_unit]
    if src_dim != dst_dim:
        raise ValueError(f"Incompatible dimensions: {src_dim} vs {dst_dim}")
    base_val = value * _UNIT_TABLE[src_dim][src_unit]
    return base_val / _UNIT_TABLE[dst_dim][dst_unit]


def normalize_records(records: list[dict[str, float | str]]) -> list[dict[str, float | str]]:
    canonical = {"length": "m", "mass": "kg", "time": "s", "bytes": "B"}
    normalized: list[dict[str, float | str]] = []
    for rec in records:
        unit = str(rec["unit"])
        dim = _UNIT_TO_DIM[unit]
        target = canonical[dim]
        normalized.append(
            {
                "metric": str(rec["metric"]),
                "value": round(convert_unit(float(rec["value"]), unit, target), 6),
                "unit": target,
            }
        )
    return normalized


def run_experiment() -> dict:
    samples: list[dict[str, float | str]] = [
        {"metric": "route_len", "value": 5.0, "unit": "mi"},
        {"metric": "parcel_wt", "value": 10.0, "unit": "lb"},
        {"metric": "job_time", "value": 2.5, "unit": "min"},
        {"metric": "blob_size", "value": 4.0, "unit": "MiB"},
        {"metric": "api_lat", "value": 250.0, "unit": "ms"},
    ]
    out = normalize_records(samples)
    return build_result(
        task_id="DE-022",
        title=str(EXPERIMENT_META["title"]),
        parameters={"records": len(samples), "dimensions": list(_UNIT_TABLE.keys())},
        metrics={
            "normalized_records": out,
            "mile_in_km": round(convert_unit(1.0, "mi", "km"), 6),
            "gib_in_mb": round(convert_unit(1.0, "GiB", "MB"), 4),
        },
        observations=[
            "Standardized all 5 multi-dimension measurements to SI/base units (m, kg, s, B).",
            "Distinguished decimal SI prefixes (MB = 10^6 B) from binary IEC units (MiB = 2^20 B).",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
