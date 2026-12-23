"""Command pattern encapsulating reversible edits with undo/redo stacks."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-005",
    "title": "Command Pattern Undo/Redo Stacks",
    "category": "software_architecture",
    "problem_statement": (
        "Model state mutations as reversible command objects with deterministic undo "
        "and redo history stacks, clearing redo branches on new mutations."
    ),
    "explanation": (
        "Each command implements execute() and undo() against a receiver document. "
        "CommandHistory pushes executed commands onto _undo and clears _redo; undo pops "
        "to _redo and reverses the change, while redo reapplies from _redo."
    ),
    "time_complexity": "O(1) stack push/pop plus command execution cost",
    "space_complexity": "O(h) for history length h",
    "applications": [
        "Text, spreadsheet, and vector graphics editor undo/redo engines",
        "Transactional job queues and macro recording/replay",
        "Reversible infrastructure/config change workflows",
    ],
    "limitations": [
        "Unbounded command stacks accumulate memory on long editing sessions.",
        "Commands touching external I/O rarely support exact inverse undo.",
    ],
    "example_input": "append 'Hello ', append 'World', undo, append 'Lab', undo, redo",
    "example_output": "final text='Hello Lab', undo_depth=2, redo_depth=0",
}


class Command(Protocol):
    def execute(self) -> None: ...
    def undo(self) -> None: ...


@dataclass(slots=True)
class TextBuffer:
    content: str = ""


class AppendText:
    def __init__(self, buf: TextBuffer, text: str) -> None:
        self._buf = buf
        self._text = text

    def execute(self) -> None:
        self._buf.content += self._text

    def undo(self) -> None:
        self._buf.content = self._buf.content[: -len(self._text)] if self._text else self._buf.content


class CommandHistory:
    def __init__(self) -> None:
        self._undo: list[Command] = []
        self._redo: list[Command] = []

    def execute(self, cmd: Command) -> None:
        cmd.execute()
        self._undo.append(cmd)
        self._redo.clear()

    def undo(self) -> bool:
        if not self._undo:
            return False
        cmd = self._undo.pop()
        cmd.undo()
        self._redo.append(cmd)
        return True

    def redo(self) -> bool:
        if not self._redo:
            return False
        cmd = self._redo.pop()
        cmd.execute()
        self._undo.append(cmd)
        return True

    @property
    def depths(self) -> tuple[int, int]:
        return len(self._undo), len(self._redo)


def run_experiment() -> dict:
    buf = TextBuffer()
    hist = CommandHistory()
    hist.execute(AppendText(buf, "Hello "))
    hist.execute(AppendText(buf, "World"))
    hist.undo()
    hist.execute(AppendText(buf, "Lab"))
    redo_after_branch = hist.redo()
    hist.undo()
    hist.redo()

    return build_result(
        task_id="SA-005",
        title=EXPERIMENT_META["title"],
        parameters={"operations": 6},
        metrics={
            "final_text": buf.content,
            "redo_blocked_after_new_branch": not redo_after_branch,
            "undo_depth": hist.depths[0],
            "redo_depth": hist.depths[1],
        },
        observations=[
            "Executing a new command after undo cleared the stale redo branch.",
            "Subsequent undo/redo cycle restored the buffer text exactly.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
