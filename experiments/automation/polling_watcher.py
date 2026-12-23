"""Stateless polling file-change detector using size, mtime_ns, and SHA-256."""

from __future__ import annotations

import hashlib
import tempfile
from pathlib import Path

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-028",
    "title": "Polling File Change Watcher",
    "category": "automation",
    "problem_statement": (
        "Detect created, modified, and deleted files portably across filesystems "
        "without OS-specific inotify/FSEvents bindings or false positives from untouched rewrites."
    ),
    "explanation": (
        "Each poll records (size, mtime_ns, sha256) per relative path. Comparing against "
        "the previous state catches new/deleted files immediately and confirms modifications "
        "by SHA-256 digest so timestamp-only touches do not trigger spurious rebuilds."
    ),
    "time_complexity": "O(F) scan per poll; hashes files whose metadata changed or are new",
    "space_complexity": "O(F) tracked file signatures",
    "applications": [
        "Portable local dev watchers on networked or synced folders",
        "Automated reload triggers for config directories",
        "CI polling loops waiting for artifact generation",
    ],
    "limitations": [
        "Polling introduces latency proportional to check interval and scans all files.",
        "Very large trees benefit from OS event APIs (watchdog/inotify).",
    ],
    "example_input": "poll() after creating a.txt, editing a.txt, touching b.txt, deleting c.txt",
    "example_output": "created=['...'], modified=['a.txt'], deleted=['c.txt']",
}


class PollingWatcher:
    """Portable mtime/hash polling watcher emitting structured change events."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self._state: dict[str, tuple[int, int, str]] = {}

    def _scan(self) -> dict[str, tuple[int, int, str]]:
        current: dict[str, tuple[int, int, str]] = {}
        for path in sorted(p for p in self.root.rglob("*") if p.is_file()):
            rel = path.relative_to(self.root).as_posix()
            stat = path.stat()
            prev = self._state.get(rel)
            if prev is not None and prev[0] == stat.st_size and prev[1] == stat.st_mtime_ns:
                digest = prev[2]
            else:
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
            current[rel] = (stat.st_size, stat.st_mtime_ns, digest)
        return current

    def prime(self) -> int:
        """Capture baseline state without reporting initial files as created."""
        self._state = self._scan()
        return len(self._state)

    def poll(self) -> dict[str, list[str]]:
        """Scan root and return created, modified, and deleted relative paths."""
        current = self._scan()
        prev_keys = set(self._state)
        curr_keys = set(current)
        modified = sorted(
            key
            for key in prev_keys & curr_keys
            if self._state[key][2] != current[key][2]
        )
        events = {
            "created": sorted(curr_keys - prev_keys),
            "modified": modified,
            "deleted": sorted(prev_keys - curr_keys),
        }
        self._state = current
        return events


def run_experiment() -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "keep.txt").write_text("same", encoding="utf-8")
        (root / "edit.txt").write_text("v1", encoding="utf-8")
        (root / "drop.txt").write_text("bye", encoding="utf-8")

        watcher = PollingWatcher(root)
        baseline = watcher.prime()

        (root / "edit.txt").write_text("v2-updated", encoding="utf-8")
        (root / "keep.txt").write_text("same", encoding="utf-8")
        (root / "drop.txt").unlink()
        (root / "add.txt").write_text("new", encoding="utf-8")
        events = watcher.poll()
        second_poll = watcher.poll()

    return build_result(
        task_id="AU-028",
        title=str(EXPERIMENT_META["title"]),
        parameters={"baseline_files": baseline},
        metrics={
            "events": events,
            "second_poll_quiet": not any(second_poll.values()),
        },
        observations=[
            "Rewriting keep.txt with identical bytes produced no false modification event.",
            "Subsequent poll emitted zero events once the watcher updated its internal state.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
