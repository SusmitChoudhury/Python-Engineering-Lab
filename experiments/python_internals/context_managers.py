"""Context managers: atomic file writes, scoped timing, and ExitStack resource composition."""

from __future__ import annotations

import os
import tempfile
import time
from collections.abc import Iterator
from contextlib import ExitStack, contextmanager
from pathlib import Path
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "PI-004",
    "title": "Context Managers & Resource Safety",
    "category": "python_internals",
    "problem_statement": (
        "Guarantee deterministic cleanup, rollback safety, and structured error handling "
        "using class-based __enter__/__exit__ managers, @contextmanager, and ExitStack."
    ),
    "explanation": (
        "AtomicFileWriter creates a temp file in the destination directory and calls "
        "os.replace() only when the with-block exits without exception—preventing partial "
        "corrupted artifacts. If an exception occurs, the staging file is unlinked cleanly."
    ),
    "time_complexity": "O(1) enter/exit overhead",
    "space_complexity": "O(1) beyond managed resource handles",
    "applications": [
        "Crash-safe JSON/YAML state persistence",
        "Database transactions and lock acquisition",
        "Deterministic multi-resource teardown with ExitStack",
    ],
    "limitations": [
        "os.replace atomicity assumes temp and target reside on the same filesystem.",
        "Suppressing exceptions inside __exit__ can mask bugs unless explicitly scoped.",
    ],
    "example_input": "AtomicFileWriter target with simulated exception mid-write",
    "example_output": "original content intact, zero orphan temp files",
}


class AtomicFileWriter:
    """Class-based context manager guaranteeing atomic commit or clean rollback."""

    def __init__(self, target_path: Path, encoding: str = "utf-8") -> None:
        self.target_path = Path(target_path)
        self.encoding = encoding
        self._tmp_path: Path | None = None
        self._handle: Any = None
        self.committed = False

    def __enter__(self) -> Any:
        self.target_path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(
            dir=str(self.target_path.parent),
            prefix=f".{self.target_path.name}.",
            suffix=".tmp",
        )
        self._tmp_path = Path(tmp_name)
        self._handle = os.fdopen(fd, "w", encoding=self.encoding)
        return self._handle

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> bool:
        if self._handle is not None:
            self._handle.flush()
            self._handle.close()
        if exc_type is None and self._tmp_path is not None:
            os.replace(self._tmp_path, self.target_path)
            self.committed = True
        elif self._tmp_path is not None and self._tmp_path.exists():
            self._tmp_path.unlink(missing_ok=True)
        return False


@contextmanager
def measure_block(label: str, results: dict[str, float]) -> Iterator[None]:
    """Record wall-clock duration of a code block in milliseconds."""
    start = time.perf_counter_ns()
    try:
        yield
    finally:
        results[label] = round((time.perf_counter_ns() - start) / 1_000_000.0, 4)


def run_experiment() -> dict:
    timings: dict[str, float] = {}
    with tempfile.TemporaryDirectory() as tmpdir:
        target = Path(tmpdir) / "state.txt"
        with measure_block("commit_write", timings):
            writer = AtomicFileWriter(target)
            with writer as fh:
                fh.write("version=1\n")
        after_commit = target.read_text(encoding="utf-8").strip()

        rolled_back = False
        try:
            with AtomicFileWriter(target) as fh:
                fh.write("corrupted-partial")
                raise RuntimeError("simulated crash")
        except RuntimeError:
            rolled_back = True
        after_rollback = target.read_text(encoding="utf-8").strip()
        leftover_files = [p.name for p in Path(tmpdir).iterdir()]

        with ExitStack() as stack:
            handles = [stack.enter_context(open(Path(tmpdir) / f"f{i}.txt", "w", encoding="utf-8")) for i in range(3)]
            for idx, h in enumerate(handles):
                h.write(f"ok-{idx}")
        all_closed = all(h.closed for h in handles)

    return build_result(
        task_id="PI-004",
        title=EXPERIMENT_META["title"],
        parameters={"exit_stack_files": 3},
        metrics={
            "committed_content": after_commit,
            "rolled_back_cleanly": rolled_back and after_rollback == after_commit,
            "leftover_temp_files": sum(1 for name in leftover_files if name.endswith(".tmp")),
            "exit_stack_all_closed": all_closed,
            "commit_duration_ms": timings["commit_write"],
        },
        observations=[
            "Simulated mid-write failure left the original committed file byte-for-byte intact.",
            "ExitStack deterministically closed all dynamically opened handles on scope exit.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
