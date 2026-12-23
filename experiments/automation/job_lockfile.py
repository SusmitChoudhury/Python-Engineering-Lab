"""Idempotent PID/TTL lockfile guard with atomic creation and stale takeover."""

from __future__ import annotations

import contextlib
import json
import os
import tempfile
import time
from pathlib import Path
from types import TracebackType

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-025",
    "title": "PID/TTL Lockfile Guard",
    "category": "automation",
    "problem_statement": (
        "Prevent overlapping cron or batch job executions using an atomic lockfile "
        "recording owner PID and expiry timestamp, while safely reclaiming stale locks."
    ),
    "explanation": (
        "File creation uses os.O_CREAT | os.O_EXCL so only one caller wins acquisition "
        "atomically. If an existing lock exceeds ttl_seconds, the guard removes the stale "
        "lock and retries once; context-manager exit releases only the caller's own lock."
    ),
    "time_complexity": "O(1) lock acquire, stale inspection, and release",
    "space_complexity": "O(1) small JSON lockfile payload",
    "applications": [
        "Preventing duplicate scheduled backup or ETL runs",
        "Serializing local CLI state updates across processes",
        "Recovering cleanly after crashed batch workers leave stale locks",
    ],
    "limitations": [
        "Relies on local POSIX/NTFS atomic O_EXCL; unsafe on some legacy NFS mounts.",
        "Stale takeover assumes jobs complete before ttl_seconds or refresh the lease.",
    ],
    "example_input": "acquire lockfile twice; simulate expired timestamp then re-acquire",
    "example_output": "second acquire blocked; expired stale lock reclaimed cleanly",
}


class LockHeldError(RuntimeError):
    """Raised when an active non-expired lockfile prevents acquisition."""


class JobLock:
    """Context-managed atomic PID/TTL lockfile guard."""

    def __init__(self, path: Path, *, ttl_seconds: float = 60.0) -> None:
        self.path = path
        self.ttl_seconds = ttl_seconds
        self._owner_pid = os.getpid()
        self._acquired = False
        self._token = ""

    def _try_create(self) -> bool:
        self._token = f"{self._owner_pid}:{time.time_ns()}"
        payload = json.dumps(
            {"pid": self._owner_pid, "created_at": time.time(), "token": self._token}
        )
        try:
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            return False
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(payload)
        return True

    def _is_stale(self) -> bool:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            created_at = float(data["created_at"])
        except (OSError, ValueError, KeyError, TypeError):
            return False
        return (time.time() - created_at) > self.ttl_seconds

    def acquire(self) -> None:
        if self._try_create():
            self._acquired = True
            return
        if self._is_stale():
            self.path.unlink(missing_ok=True)
            if self._try_create():
                self._acquired = True
                return
        raise LockHeldError(f"lock already held: {self.path}")

    def release(self) -> None:
        if not self._acquired:
            return
        with contextlib.suppress(OSError, ValueError):
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if data.get("token") == self._token:
                self.path.unlink(missing_ok=True)
        self._acquired = False

    def __enter__(self) -> JobLock:
        self.acquire()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.release()


def run_experiment() -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        lock_path = Path(tmp) / "job.lock"
        blocked = False
        with JobLock(lock_path, ttl_seconds=60.0):
            try:
                JobLock(lock_path, ttl_seconds=60.0).acquire()
            except LockHeldError:
                blocked = True
        released = not lock_path.exists()

        lock_path.write_text(json.dumps({"pid": 99999, "created_at": 1.0, "token": "old"}), encoding="utf-8")
        with JobLock(lock_path, ttl_seconds=10.0):
            reclaimed = lock_path.exists()

    return build_result(
        task_id="AU-025",
        title=str(EXPERIMENT_META["title"]),
        parameters={"ttl_seconds": 60.0},
        metrics={
            "contending_acquire_blocked": blocked,
            "released_on_exit": released,
            "stale_lock_reclaimed": reclaimed,
            "clean_after_stale_exit": not lock_path.exists(),
        },
        observations=[
            "Atomic O_CREAT|O_EXCL prevented a second overlapping acquisition while held.",
            "Expired lockfile metadata was safely reclaimed and cleaned up on context exit.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
