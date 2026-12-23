"""TCP slow-start and AIMD congestion window simulator (Reno-style)."""

from __future__ import annotations

from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "SN-006",
    "title": "TCP Congestion Control Sim",
    "category": "systems_networking",
    "problem_statement": (
        "Simulate TCP Reno congestion window (cwnd) dynamics across slow start, "
        "congestion avoidance (AIMD), triple-duplicate ACK fast recovery, and RTO timeout."
    ),
    "explanation": (
        "Each RTT with no loss doubles cwnd while cwnd < ssthresh (slow start), then adds "
        "1 MSS per RTT (additive increase). A triple-dup ACK halves ssthresh and sets "
        "cwnd = ssthresh; a timeout sets ssthresh = max(2, cwnd // 2) and resets cwnd = 1."
    ),
    "time_complexity": "O(r) for r simulated RTT rounds",
    "space_complexity": "O(r) to record window trajectory",
    "applications": [
        "Teaching transport-layer throughput sawtooth behavior",
        "Comparing loss sensitivity of slow start vs AIMD",
        "Discrete-round capacity and bufferbloat experiments",
    ],
    "limitations": [
        "Models per-RTT discrete events without packet pacing, SACK, or BBR delay probing.",
        "Assumes unlimited receiver advertised window (rwnd).",
    ],
    "example_input": "rounds=14, initial_ssthresh=16, dup_ack_rounds={8}, timeout_rounds={12}",
    "example_output": "cwnd trace showing exponential growth, linear ramp, halving, and reset to 1",
}


def simulate_tcp_congestion(
    rounds: int,
    *,
    initial_cwnd: float = 1.0,
    initial_ssthresh: float = 16.0,
    dup_ack_rounds: set[int] | None = None,
    timeout_rounds: set[int] | None = None,
) -> list[dict[str, float | str]]:
    """Simulate Reno-style TCP cwnd evolution over discrete RTT rounds."""
    if rounds <= 0:
        raise ValueError("rounds must be positive")
    dups = dup_ack_rounds or set()
    timeouts = timeout_rounds or set()
    cwnd = float(initial_cwnd)
    ssthresh = float(initial_ssthresh)
    trace: list[dict[str, float | str]] = []

    for rtt in range(1, rounds + 1):
        if rtt in timeouts:
            ssthresh = max(2.0, cwnd / 2.0)
            cwnd = 1.0
            phase = "timeout_reset"
        elif rtt in dups:
            ssthresh = max(2.0, cwnd / 2.0)
            cwnd = ssthresh
            phase = "fast_recovery"
        elif cwnd < ssthresh:
            cwnd = min(ssthresh, cwnd * 2.0)
            phase = "slow_start"
        else:
            cwnd += 1.0
            phase = "aimd"
        trace.append({"rtt": float(rtt), "cwnd": cwnd, "ssthresh": ssthresh, "phase": phase})
    return trace


def run_experiment() -> dict[str, Any]:
    trace = simulate_tcp_congestion(15, initial_ssthresh=16.0, dup_ack_rounds={8}, timeout_rounds={12})
    cwnds = [float(row["cwnd"]) for row in trace]
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"rounds": 15, "initial_ssthresh": 16.0, "dup_ack": [8], "timeout": [12]},
        metrics={
            "peak_cwnd": max(cwnds),
            "final_cwnd": cwnds[-1],
            "mean_cwnd": round(sum(cwnds) / len(cwnds), 3),
            "cwnd_trace": cwnds,
        },
        observations=[
            "cwnd doubled each RTT in slow start until reaching ssthresh=16.",
            "Triple-dup ACK halved cwnd multiplicatively; timeout dropped cwnd back to 1 MSS.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
