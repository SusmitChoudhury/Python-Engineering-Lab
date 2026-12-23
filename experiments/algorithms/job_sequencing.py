"""Greedy Job Sequencing with deadlines accelerated by Disjoint Set slot jumping."""

from __future__ import annotations

from collections.abc import Sequence

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AL-027",
    "title": "Job Sequencing with Deadlines",
    "category": "algorithms",
    "problem_statement": (
        "Schedule unit-duration jobs with integer deadlines and profits to maximize total "
        "profit when at most one job executes per time slot."
    ),
    "explanation": (
        "Jobs are sorted descending by profit. Each job claims the latest free slot <= its "
        "deadline using a Union-Find parent array pointing to the nearest available earlier "
        "slot, avoiding the classic O(n^2) backward linear slot scan."
    ),
    "time_complexity": "O(n log n) due to profit sort plus near-O(1) slot jumping",
    "space_complexity": "O(max_deadline)",
    "applications": [
        "Unit-length SLA task selection under slot contention",
        "Ad campaign impression slot allocation",
        "Order dispatch prioritization with cutoff times",
    ],
    "limitations": [
        "Assumes every job requires exactly 1 unit time slot.",
        "Jobs with deadline <= 0 cannot be scheduled and are skipped.",
    ],
    "example_input": "[('J1',2,100),('J2',1,19),('J3',2,27),('J4',1,25),('J5',3,15)]",
    "example_output": "profit=142, schedule=['J3','J1','J5']",
}

DeadlineJob = tuple[str, int, float]


def schedule_jobs_deadlines(jobs: Sequence[DeadlineJob]) -> tuple[float, list[tuple[int, str]]]:
    """Return (total_profit, sorted list of (slot_1indexed, job_id))."""
    valid = [j for j in jobs if j[1] > 0 and j[2] > 0]
    if not valid:
        return 0.0, []
    max_deadline = max(j[1] for j in valid)
    # parent[s] points to largest free slot <= s (0 means none free).
    parent = list(range(max_deadline + 1))

    def find_free(slot: int) -> int:
        while parent[slot] != slot:
            parent[slot] = parent[parent[slot]]
            slot = parent[slot]
        return slot

    ordered = sorted(valid, key=lambda j: j[2], reverse=True)
    assigned: list[tuple[int, str]] = []
    total_profit = 0.0

    for job_id, deadline, profit in ordered:
        slot = find_free(min(deadline, max_deadline))
        if slot > 0:
            parent[slot] = find_free(slot - 1)
            assigned.append((slot, job_id))
            total_profit += float(profit)

    assigned.sort()
    return total_profit, assigned


def run_experiment() -> dict:
    jobs: list[DeadlineJob] = [
        ("J1", 2, 100),
        ("J2", 1, 19),
        ("J3", 2, 27),
        ("J4", 1, 25),
        ("J5", 3, 15),
    ]
    profit, schedule = schedule_jobs_deadlines(jobs)
    return build_result(
        task_id="AL-027",
        title=str(EXPERIMENT_META["title"]),
        parameters={"job_count": len(jobs)},
        metrics={
            "total_profit": profit,
            "scheduled_count": len(schedule),
            "schedule": [list(item) for item in schedule],
        },
        observations=[
            "Union-Find slot jumping assigned each job in near-constant amortized time.",
            "Placing high-profit J1 in slot 2 preserved slot 1 for J3 (deadline 2).",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
