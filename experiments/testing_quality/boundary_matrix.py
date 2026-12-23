"""Min, max, and off-by-one boundary value test matrix generator."""

from __future__ import annotations

from itertools import product

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-005",
    "title": "Boundary Matrix",
    "category": "testing_quality",
    "problem_statement": (
        "Derive deterministic boundary-value analysis (BVA) cases including below-min, "
        "min, min+1, nominal, max-1, max, and above-max across multiple numeric parameters."
    ),
    "explanation": (
        "Off-by-one defects cluster at range endpoints. Generating the 7-point robust BVA "
        "set per parameter and combining them either as one-at-a-time slices (linear) or "
        "full Cartesian products catches validation and clamping bugs systematically."
    ),
    "time_complexity": "O(P) single-fault BVA, O(k^P) robust Cartesian",
    "space_complexity": "O(cases * P)",
    "applications": [
        "Input validation tests for REST query ranges and pagination",
        "Integer overflow and clamping verification in codecs",
        "Generating concise regression matrices for numeric APIs",
    ],
    "limitations": [
        "Cartesian explosion makes full combinations impractical past 4-5 parameters.",
        "Assumes independent numeric ranges without cross-field constraints.",
    ],
    "example_input": "Ranges age:[0,120], discount:[0,50], qty:[1,100]",
    "example_output": "Single-fault BVA matrix and out-of-range rejection rate",
}


def boundary_points(low: int, high: int, *, include_outside: bool = True) -> list[int]:
    """Return deduplicated sorted BVA points for an integer closed interval [low, high]."""
    if low > high:
        raise ValueError("low must be <= high")
    mid = low + (high - low) // 2
    pts = [low, low + 1, mid, high - 1, high]
    if include_outside:
        pts.extend([low - 1, high + 1])
    return sorted(set(pts))


def single_fault_matrix(ranges: dict[str, tuple[int, int]]) -> list[dict[str, int]]:
    """Vary one parameter across its boundary points while holding others at nominal."""
    nominals = {k: lo + (hi - lo) // 2 for k, (lo, hi) in ranges.items()}
    cases: list[dict[str, int]] = [dict(nominals)]
    seen = {tuple(nominals.values())}
    for key, (lo, hi) in ranges.items():
        for val in boundary_points(lo, hi, include_outside=True):
            case = dict(nominals)
            case[key] = val
            sig = tuple(case.values())
            if sig not in seen:
                seen.add(sig)
                cases.append(case)
    return cases


def cartesian_matrix(
    ranges: dict[str, tuple[int, int]],
    *,
    include_outside: bool = False,
) -> list[dict[str, int]]:
    """Return Cartesian product of boundary points across all parameters."""
    keys = list(ranges)
    value_lists = [boundary_points(lo, hi, include_outside=include_outside) for lo, hi in ranges.values()]
    return [dict(zip(keys, combo, strict=True)) for combo in product(*value_lists)]


def run_experiment() -> dict:
    ranges = {"age": (0, 120), "discount": (0, 50), "qty": (1, 100)}
    linear = single_fault_matrix(ranges)
    full = cartesian_matrix(ranges, include_outside=False)

    def validate(case: dict[str, int]) -> bool:
        return all(lo <= case[k] <= hi for k, (lo, hi) in ranges.items())

    invalid_linear = sum(1 for c in linear if not validate(c))
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"parameters": len(ranges), "ranges": {k: list(v) for k, v in ranges.items()}},
        metrics={
            "single_fault_cases": len(linear),
            "single_fault_invalid": invalid_linear,
            "cartesian_in_range_cases": len(full),
            "reduction_ratio": round(len(full) / len(linear), 2),
        },
        observations=[
            f"Single-fault BVA needed {len(linear)} cases vs {len(full)} Cartesian boundary combos.",
            f"Captured {invalid_linear} out-of-range probes (two per parameter endpoint).",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
