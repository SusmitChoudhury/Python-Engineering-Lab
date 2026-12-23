"""Zero-copy buffer slicing and in-place views via array and memoryview."""

from __future__ import annotations

import sys
from array import array

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-026",
    "title": "array and memoryview Zero-Copy Slicing",
    "category": "python_internals",
    "problem_statement": (
        "Slice and mutate contiguous typed numeric or byte buffers in place without "
        "allocating intermediate Python lists or copying underlying byte storage."
    ),
    "explanation": (
        "array('i', ...) stores raw C integers contiguously. Wrapping it in memoryview "
        "exposes the buffer protocol so slices share the exact same underlying memory: "
        "writes through a sub-view mutate the original buffer immediately with O(1) view creation."
    ),
    "time_complexity": "O(1) slice view creation; O(K) to update K elements in slice",
    "space_complexity": "O(1) overhead per view object (no element copy)",
    "applications": [
        "Network packet framing and protocol header manipulation",
        "Zero-copy binary file and image ROI processing",
        "Compact numeric buffers when NumPy is unavailable",
    ],
    "limitations": [
        "Resizing the underlying bytearray fails while exported memoryviews remain active.",
        "memoryview requires explicit release() or context manager for deterministic cleanup.",
    ],
    "example_input": "array('i', [10, 20, 30, 40, 50, 60]); scale slice [2:5] by 10",
    "example_output": "original array becomes [10, 20, 300, 400, 500, 60] without copying",
}


def scale_slice_in_place(buf: array[int], start: int, stop: int, factor: int) -> dict[str, object]:
    """Mutate a typed integer array slice through a zero-copy memoryview."""
    with memoryview(buf) as view, view[start:stop] as sub:
        sub_is_contiguous = sub.c_contiguous
        itemsize = sub.itemsize
        for idx in range(len(sub)):
            sub[idx] *= factor
        snapshot = sub.tolist()
    return {
        "updated_values": list(buf),
        "slice_values": snapshot,
        "slice_c_contiguous": sub_is_contiguous,
        "itemsize_bytes": itemsize,
    }


def byte_copy_vs_view_size(payload_bytes: int = 4096) -> dict[str, int]:
    """Compare memory footprint of a bytes copy versus a memoryview slice."""
    data = bytearray(payload_bytes)
    copy_slice = bytes(data[100:2100])
    with memoryview(data) as view, view[100:2100] as sub:
        return {
            "bytes_copy_size": sys.getsizeof(copy_slice),
            "memoryview_obj_size": sys.getsizeof(sub),
            "shared_nbytes": sub.nbytes,
        }


def run_experiment() -> dict:
    buf = array("i", [10, 20, 30, 40, 50, 60])
    mutated = scale_slice_in_place(buf, 2, 5, 10)
    sizes = byte_copy_vs_view_size(4096)
    return build_result(
        task_id="PI-026",
        title=str(EXPERIMENT_META["title"]),
        parameters={"initial": [10, 20, 30, 40, 50, 60], "slice": "2:5", "factor": 10},
        metrics={
            **mutated,
            **sizes,
            "view_smaller_than_copy": sizes["memoryview_obj_size"] < sizes["bytes_copy_size"],
        },
        observations=[
            "Mutating the memoryview sub-slice updated the backing array('i') directly in place.",
            f"memoryview object used {sizes['memoryview_obj_size']} B vs {sizes['bytes_copy_size']} B for a copied slice.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
