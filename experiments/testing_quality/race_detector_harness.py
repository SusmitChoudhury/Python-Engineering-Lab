"""Thread race detector harness comparing unlocked vs mutex-protected counters."""

from __future__ import annotations

import threading
import time

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-027",
    "title": "Race Detector Harness",
    "category": "testing_quality",
    "problem_statement": (
        "Spawn concurrent worker threads performing read-modify-write updates with and "
        "without a mutex lock to detect lost-update data races deterministically."
    ),
    "explanation": (
        "CPython's GIL does not make compound read-modify-write operations atomic across "
        "bytecode instructions or yields. Comparing actual totals against threads * increments "
        "reveals lost updates immediately, while threading.Lock guarantees exactness."
    ),
    "time_complexity": "O(T * N) thread updates",
    "space_complexity": "O(T) thread handles",
    "applications": [
        "Regression tests verifying mutex coverage on shared metrics counters",
        "Demonstrating why check-then-act patterns fail under concurrency",
        "Stress-testing thread-safe wrappers before deployment",
    ],
    "limitations": [
        "A passing unlocked run does not prove race-freedom across schedulers.",
        "Explicit yield delay amplifies interleaving for reproducible teaching demos.",
    ],
    "example_input": "6 threads x 200 increments (expected 1200)",
    "example_output": "Unlocked lost updates vs locked exact 1200 count",
}


def run_counter_trial(
    *,
    threads: int = 6,
    increments: int = 200,
    locked: bool = True,
    yield_every: int = 20,
) -> dict[str, int | bool]:
    """Execute concurrent counter increments and report expected vs observed total."""
    total = 0
    guard = threading.Lock()
    barrier = threading.Barrier(threads)

    def _worker() -> None:
        nonlocal total
        barrier.wait()
        for step in range(increments):
            if locked:
                with guard:
                    cur = total
                    if step % yield_every == 0:
                        time.sleep(0)
                    total = cur + 1
            else:
                cur = total
                if step % yield_every == 0:
                    time.sleep(0)
                total = cur + 1

    workers = [threading.Thread(target=_worker) for _ in range(threads)]
    for t in workers:
        t.start()
    for t in workers:
        t.join()

    expected = threads * increments
    return {
        "expected": expected,
        "observed": total,
        "lost_updates": expected - total,
        "race_detected": total != expected,
    }


def run_experiment() -> dict:
    unsafe = run_counter_trial(threads=6, increments=200, locked=False, yield_every=5)
    safe = run_counter_trial(threads=6, increments=200, locked=True, yield_every=5)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"threads": 6, "increments_per_thread": 200},
        metrics={
            "expected_total": safe["expected"],
            "unsafe_observed": unsafe["observed"],
            "unsafe_lost_updates": unsafe["lost_updates"],
            "safe_observed": safe["observed"],
            "safe_race_detected": safe["race_detected"],
        },
        observations=[
            f"Unlocked read-modify-write lost {unsafe['lost_updates']} of {unsafe['expected']} updates.",
            f"Mutex-protected counter reached exact total {safe['observed']} with zero lost updates.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
