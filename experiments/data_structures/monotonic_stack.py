"""Monotonic Stack solving next-greater element, daily spans, and largest histogram rectangle."""

from __future__ import annotations

from collections.abc import Sequence

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "DS-029",
    "title": "Monotonic Stack Applications",
    "category": "data_structures",
    "problem_statement": (
        "Find nearest greater elements and maximum-area axis-aligned histogram rectangles in "
        "linear time instead of O(n^2) pairwise expansion."
    ),
    "explanation": (
        "Maintaining indices in strictly decreasing (or increasing) value order resolves every "
        "popped element's nearest boundary at the moment a violating bar arrives. Each index is "
        "pushed once and popped at most once, guaranteeing O(n) total work."
    ),
    "time_complexity": "O(n) for next_greater, stock_span, and largest_histogram_area",
    "space_complexity": "O(n)",
    "applications": [
        "Largest rectangle in binary matrices and layout packing",
        "Financial span and next-peak breakout indicators",
        "Compiler dominance and nearest-smaller-value queries",
    ],
    "limitations": [
        "Specialized for nearest-boundary order queries rather than general search.",
        "Non-negative heights assumed for histogram area interpretation.",
    ],
    "example_input": "heights=[2,1,5,6,2,3]",
    "example_output": "largest_area=10, next_greater=[5,5,6,-1,3,-1]",
}


def next_greater_elements(values: Sequence[float]) -> list[int]:
    """Return index of the first strictly greater element to the right, or -1."""
    res = [-1] * len(values)
    stack: list[int] = []
    for i, val in enumerate(values):
        while stack and values[stack[-1]] < val:
            res[stack.pop()] = i
        stack.append(i)
    return res


def stock_span(prices: Sequence[float]) -> list[int]:
    """Return count of consecutive days up to today with price <= today's price."""
    spans = [1] * len(prices)
    stack: list[int] = []
    for i, price in enumerate(prices):
        while stack and prices[stack[-1]] <= price:
            stack.pop()
        spans[i] = i + 1 if not stack else i - stack[-1]
        stack.append(i)
    return spans


def largest_histogram_area(heights: Sequence[int]) -> int:
    """Return maximum rectangular area formed by contiguous histogram bars."""
    stack: list[int] = []
    best = 0
    for i in range(len(heights) + 1):
        curr = heights[i] if i < len(heights) else -1
        while stack and heights[stack[-1]] > curr:
            h = heights[stack.pop()]
            width = i if not stack else i - stack[-1] - 1
            best = max(best, h * width)
        stack.append(i)
    return best


def run_experiment() -> dict:
    heights = [2, 1, 5, 6, 2, 3]
    prices = [100, 80, 60, 70, 60, 75, 85]
    nge_idx = next_greater_elements(heights)
    return build_result(
        task_id="DS-029",
        title=str(EXPERIMENT_META["title"]),
        parameters={"heights": heights, "prices": prices},
        metrics={
            "largest_histogram_area": largest_histogram_area(heights),
            "next_greater_indices": nge_idx,
            "stock_spans": stock_span(prices),
        },
        observations=[
            "Appending a sentinel height of -1 flushed remaining increasing bars in one loop.",
            "Every index was pushed and popped at most once, keeping all three routines linear.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
