"""Hash-chained tamper-evident append-only audit trail logger."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SA-031",
    "title": "Tamper-Evident Hash-Chained Audit Log",
    "category": "software_architecture",
    "problem_statement": (
        "Detect silent historical edits or deletions in append-only event logs by linking "
        "every entry to the SHA-256 digest of its predecessor."
    ),
    "explanation": (
        "Entry i computes entry_hash = SHA256(prev_hash + '|' + canonical_json(payload)). "
        "Verification walks from genesis ('0'*64) and immediately pinpoints the first "
        "entry index whose stored hash or linkage breaks."
    ),
    "time_complexity": "O(1) append, O(N) full-chain verification",
    "space_complexity": "O(N) audit records",
    "applications": [
        "Compliance and admin-action audit trails",
        "Immutable execution history verification",
        "Lightweight tamper-evident local ledgers",
    ],
    "limitations": [
        "Without external anchoring (signing/remote store), rewriting the entire tail re-chains hashes.",
        "Full verification scans linearly from entry 0.",
    ],
    "example_input": "Append 4 audit events, verify, tamper entry[1], verify again",
    "example_output": "clean valid=True, tampered broken_index=1",
}


@dataclass(frozen=True)
class AuditEntry:
    seq: int
    actor: str
    action: str
    prev_hash: str
    entry_hash: str


class AuditChain:
    GENESIS = "0" * 64

    def __init__(self) -> None:
        self.entries: list[AuditEntry] = []

    @staticmethod
    def _compute_hash(seq: int, actor: str, action: str, prev_hash: str) -> str:
        body = json.dumps({"seq": seq, "actor": actor, "action": action, "prev_hash": prev_hash}, sort_keys=True)
        return hashlib.sha256(body.encode("utf-8")).hexdigest()

    def append(self, actor: str, action: str) -> AuditEntry:
        prev = self.entries[-1].entry_hash if self.entries else self.GENESIS
        seq = len(self.entries)
        digest = self._compute_hash(seq, actor, action, prev)
        entry = AuditEntry(seq=seq, actor=actor, action=action, prev_hash=prev, entry_hash=digest)
        self.entries.append(entry)
        return entry

    def verify(self) -> tuple[bool, int | None]:
        expected_prev = self.GENESIS
        for idx, entry in enumerate(self.entries):
            if entry.prev_hash != expected_prev:
                return False, idx
            recomputed = self._compute_hash(entry.seq, entry.actor, entry.action, entry.prev_hash)
            if entry.entry_hash != recomputed:
                return False, idx
            expected_prev = entry.entry_hash
        return True, None


def run_experiment() -> dict:
    chain = AuditChain()
    for actor, action in [("bot", "run_start"), ("bot", "tests_pass"), ("owner", "pr_merge"), ("netlify", "deploy")]:
        chain.append(actor, action)

    clean_ok, _ = chain.verify()
    tampered_dict = asdict(chain.entries[1])
    tampered_dict["action"] = "tests_skipped"
    chain.entries[1] = AuditEntry(**tampered_dict)
    tamper_ok, broken_idx = chain.verify()

    return build_result(
        task_id="SA-031",
        title=str(EXPERIMENT_META["title"]),
        parameters={"entries": len(chain.entries)},
        metrics={
            "clean_verified": clean_ok,
            "tamper_detected": not tamper_ok,
            "broken_entry_index": broken_idx,
        },
        observations=[
            "Full 4-entry chain verified cleanly from genesis hash.",
            f"Mutating entry[1] broke verification immediately at index {broken_idx}.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
