"""Andrew's Monotone Chain algorithm for 2D convex hull computation."""

from __future__ import annotations

from collections.abc import Sequence

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-028",
    "title": "Andrew Monotone Chain Convex Hull",
    "category": "algorithms",
    "problem_statement": (
        "Compute the minimal convex polygon enclosing a set of 2D points accurately and "
        "without fragile polar-angle trigonometry."
    ),
    "explanation": (
        "Sorting unique points lexicographically by (x, y) avoids atan2 precision issues. "
        "Building lower and upper hulls pops right-turn or collinear points using the 2D cross "
        "product, producing vertices in counter-clockwise order."
    ),
    "time_complexity": "O(n log n) dominated by lexicographic sort",
    "space_complexity": "O(n)",
    "applications": [
        "Collision broad-phase bounding polygons in games/CAD",
        "Geospatial cluster envelope mapping",
        "Outlier boundary and rotating-calipers diameter computation",
    ],
    "limitations": [
        "2D planar points only; 3D requires Quickhull or incremental convex hull.",
        "Drops strictly collinear interior boundary points by default.",
    ],
    "example_input": "[(0,0),(2,0),(2,2),(0,2),(1,1),(1,0)]",
    "example_output": "hull=[(0,0),(2,0),(2,2),(0,2)], area=4.0",
}

Point = tuple[float, float]


def _cross(o: Point, a: Point, b: Point) -> float:
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def convex_hull(points: Sequence[Point]) -> list[Point]:
    pts = sorted(set(points))
    if len(pts) <= 2:
        return pts

    lower: list[Point] = []
    for p in pts:
        while len(lower) >= 2 and _cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)

    upper: list[Point] = []
    for p in reversed(pts):
        while len(upper) >= 2 and _cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)

    return lower[:-1] + upper[:-1]


def polygon_area(hull: Sequence[Point]) -> float:
    n = len(hull)
    if n < 3:
        return 0.0
    total = 0.0
    for i in range(n):
        x1, y1 = hull[i]
        x2, y2 = hull[(i + 1) % n]
        total += x1 * y2 - x2 * y1
    return abs(total) * 0.5


def run_experiment() -> dict:
    pts: list[Point] = [
        (0, 0),
        (2, 0),
        (2, 2),
        (0, 2),
        (1, 1),
        (1, 0),
        (0.5, 1.2),
        (1.5, 0.8),
        (2, 1),
    ]
    hull = convex_hull(pts)
    return build_result(
        task_id="AL-028",
        title=str(EXPERIMENT_META["title"]),
        parameters={"input_points": len(pts)},
        metrics={
            "hull_vertices": len(hull),
            "hull": [list(p) for p in hull],
            "hull_area": polygon_area(hull),
        },
        observations=[
            "Cross-product orientation tests avoided floating-point atan2 singularities.",
            "Interior and collinear edge points were stripped cleanly from the CCW boundary.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
