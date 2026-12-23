"""A* heuristic grid pathfinding with admissible Manhattan heuristic."""

from __future__ import annotations

import heapq
from collections.abc import Sequence

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-015",
    "title": "A* Grid Pathfinding",
    "category": "algorithms",
    "problem_statement": (
        "Find an optimal shortest path between start and goal cells on an obstacle grid while "
        "expanding far fewer states than uninformed Dijkstra search."
    ),
    "explanation": (
        "A* orders open-set candidates by f(n) = g(n) + h(n), combining exact path cost g(n) "
        "with an admissible, consistent Manhattan distance heuristic h(n). Because h never "
        "overestimates remaining 4-neighbor steps, the first pop of the goal is optimal."
    ),
    "time_complexity": "O(E log V) worst case; typically much faster with informative heuristic",
    "space_complexity": "O(V) for g-score, parent map, and priority queue",
    "applications": [
        "Robotics and warehouse AGV grid navigation",
        "Video-game NPC route planning",
        "PCB routing and floorplan maze solvers",
    ],
    "limitations": [
        "4-directional moves only unless heuristic and neighbor offsets allow diagonals.",
        "An inadmissible heuristic trades optimality for speed.",
    ],
    "example_input": "5x5 grid with wall column; start=(0,0), goal=(4,4)",
    "example_output": "path_length=9 (8 moves), fewer expansions than BFS",
}

Coord = tuple[int, int]


def astar_grid(
    grid: Sequence[Sequence[int]],
    start: Coord,
    goal: Coord,
) -> tuple[list[Coord], int]:
    """Return (shortest_path, nodes_expanded) on a 0=open, 1=wall grid."""
    rows, cols = len(grid), len(grid[0])
    if grid[start[0]][start[1]] != 0 or grid[goal[0]][goal[1]] != 0:
        return [], 0

    def h(cell: Coord) -> int:
        return abs(cell[0] - goal[0]) + abs(cell[1] - goal[1])

    open_heap: list[tuple[int, int, Coord]] = [(h(start), 0, start)]
    g_score: dict[Coord, int] = {start: 0}
    came_from: dict[Coord, Coord] = {}
    expanded = 0

    while open_heap:
        _, g, curr = heapq.heappop(open_heap)
        if g != g_score.get(curr):
            continue
        expanded += 1
        if curr == goal:
            path = [curr]
            while curr in came_from:
                curr = came_from[curr]
                path.append(curr)
            path.reverse()
            return path, expanded

        r, c = curr
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] == 0:
                nxt = (nr, nc)
                tentative = g + 1
                if tentative < g_score.get(nxt, 1_000_000_000):
                    g_score[nxt] = tentative
                    came_from[nxt] = curr
                    heapq.heappush(open_heap, (tentative + h(nxt), tentative, nxt))

    return [], expanded


def run_experiment() -> dict:
    grid = [
        [0, 0, 0, 1, 0, 0],
        [0, 1, 0, 1, 0, 0],
        [0, 1, 0, 0, 0, 1],
        [0, 1, 1, 1, 0, 0],
        [0, 0, 0, 0, 0, 0],
    ]
    path, expanded = astar_grid(grid, (0, 0), (4, 5))
    return build_result(
        task_id="AL-015",
        title=str(EXPERIMENT_META["title"]),
        parameters={"grid_shape": [5, 6], "start": [0, 0], "goal": [4, 5]},
        metrics={
            "found": bool(path),
            "moves": len(path) - 1 if path else -1,
            "nodes_expanded": expanded,
            "path": [list(p) for p in path],
        },
        observations=[
            "Admissible Manhattan heuristic steered search straight around the vertical barrier.",
            "Stale heap entries were skipped by comparing popped g against g_score[curr].",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
