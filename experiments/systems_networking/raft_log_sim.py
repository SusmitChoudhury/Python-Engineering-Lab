"""Raft term and AppendEntries log matching simulator."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-029",
    "title": "Raft Log Matching Simulator",
    "category": "systems_networking",
    "problem_statement": (
        "Model Raft AppendEntries consistency checks ensuring followers reject stale terms "
        "or mismatched (prev_log_index, prev_log_term), truncate conflicting tails, and "
        "advance commit_index safely once replicated."
    ),
    "explanation": (
        "Each log entry stores (term, command) indexed starting at 1. On AppendEntries, a "
        "follower rejects old terms or missing/mismatched prev_log entries; on match it "
        "deletes conflicting suffixes from the first term mismatch, appends new entries, "
        "and updates commit_index = min(leader_commit, len(log))."
    ),
    "time_complexity": "O(m) per AppendEntries RPC carrying m entries",
    "space_complexity": "O(L) stored log entries per node",
    "applications": [
        "Consensus protocol verification (etcd/Consul/CockroachDB)",
        "Demonstrating Raft Log Matching safety property",
        "Testing split-brain stale-tail truncation",
    ],
    "limitations": [
        "Models AppendEntries replication logic only; omits randomized election timeouts and snapshots.",
        "Single-process simulation without disk persistence or RPC retries.",
    ],
    "example_input": "follower holds stale term-1 suffix; term-2 leader replicates new entries",
    "example_output": "initial mismatch rejected, backoff succeeds, stale suffix overwritten",
}


@dataclass(frozen=True)
class LogEntry:
    term: int
    command: str


class RaftReplica:
    """Follower-side Raft state enforcing term and Log Matching checks."""

    def __init__(self, node_id: str, term: int = 0, log: list[LogEntry] | None = None) -> None:
        self.node_id = node_id
        self.current_term = term
        self.log: list[LogEntry] = list(log or [])
        self.commit_index = 0

    def term_at(self, index: int) -> int:
        if index == 0:
            return 0
        return self.log[index - 1].term

    def append_entries(
        self,
        *,
        leader_term: int,
        prev_log_index: int,
        prev_log_term: int,
        entries: list[LogEntry],
        leader_commit: int,
    ) -> bool:
        if leader_term < self.current_term:
            return False
        self.current_term = leader_term
        if prev_log_index > len(self.log):
            return False
        if self.term_at(prev_log_index) != prev_log_term:
            return False

        pos = prev_log_index
        for entry in entries:
            if pos < len(self.log):
                if self.log[pos].term != entry.term:
                    del self.log[pos:]
                    self.log.append(entry)
            else:
                self.log.append(entry)
            pos += 1

        if leader_commit > self.commit_index:
            self.commit_index = min(leader_commit, len(self.log))
        return True


def run_experiment() -> dict[str, Any]:
    follower = RaftReplica(
        "f1",
        term=1,
        log=[LogEntry(1, "x=1"), LogEntry(1, "stale=9")],
    )
    rejected_stale_term = follower.append_entries(
        leader_term=0, prev_log_index=0, prev_log_term=0, entries=[], leader_commit=0
    )
    rejected_gap = follower.append_entries(
        leader_term=2,
        prev_log_index=2,
        prev_log_term=2,
        entries=[LogEntry(2, "y=2")],
        leader_commit=3,
    )
    accepted_repair = follower.append_entries(
        leader_term=2,
        prev_log_index=1,
        prev_log_term=1,
        entries=[LogEntry(2, "y=2"), LogEntry(2, "z=3")],
        leader_commit=3,
    )
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"leader_term": 2, "stale_suffix_command": "stale=9"},
        metrics={
            "rejected_stale_term": not rejected_stale_term,
            "rejected_prev_term_mismatch": not rejected_gap,
            "repair_accepted": accepted_repair,
            "final_log": [(e.term, e.command) for e in follower.log],
            "commit_index": follower.commit_index,
        },
        observations=[
            "Mismatched prev_log_term forced leader backoff until index 1 matched term 1.",
            "Conflicting suffix 'stale=9' was truncated and replaced by committed term-2 entries.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
