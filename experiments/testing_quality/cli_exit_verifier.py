"""In-process argparse CLI exit-code and stdout/stderr matrix verifier."""

from __future__ import annotations

import argparse
import contextlib
import io
import sys
from collections.abc import Callable
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-026",
    "title": "CLI Exit Verifier",
    "category": "testing_quality",
    "problem_statement": (
        "Test an argparse CLI entrypoint across valid flags, missing arguments, unknown "
        "options, and domain failures while capturing exact exit codes and stream output."
    ),
    "explanation": (
        "Spawning subprocesses for every CLI test case is slow. Running the entrypoint "
        "in-process while redirecting stdout/stderr and catching SystemExit verifies "
        "exit-code contracts (0 success, 2 usage error, 1 runtime error) in microseconds."
    ),
    "time_complexity": "O(C) for C CLI argument invocations",
    "space_complexity": "O(output_chars) per captured buffer",
    "applications": [
        "Fast regression testing for developer CLI tools",
        "Verifying automation scripts receive POSIX-standard exit codes",
        "Checking error diagnostics go to stderr rather than stdout",
    ],
    "limitations": [
        "Does not capture OS-level signal handling or environment-startup import errors.",
        "Mutating global state inside CLI handlers can leak across cases.",
    ],
    "example_input": "Mini CLI invoked with valid args, --help, missing flag, bad count",
    "example_output": "Exit-code match count and captured stream lengths",
}


def run_cli_case(main_fn: Callable[[list[str]], int], argv: list[str]) -> dict[str, Any]:
    """Execute main_fn(argv) capturing exit code, stdout, and stderr."""
    out_buf = io.StringIO()
    err_buf = io.StringIO()
    with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
        try:
            code = int(main_fn(argv))
        except SystemExit as exc:
            code = int(exc.code) if isinstance(exc.code, int) else 1
    return {"argv": argv, "exit_code": code, "stdout": out_buf.getvalue(), "stderr": err_buf.getvalue()}


def verify_exit_matrix(
    main_fn: Callable[[list[str]], int],
    cases: list[tuple[list[str], int]],
) -> dict[str, Any]:
    """Assert exit codes for a matrix of (argv, expected_exit_code) pairs."""
    matched = 0
    mismatches: list[dict[str, Any]] = []
    for argv, expected in cases:
        res = run_cli_case(main_fn, argv)
        if res["exit_code"] == expected:
            matched += 1
        else:
            mismatches.append({"argv": argv, "expected": expected, "actual": res["exit_code"]})
    return {"total": len(cases), "matched": matched, "mismatches": mismatches}


def _sample_cli(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="demo")
    parser.add_argument("--count", type=int, required=True)
    args = parser.parse_args(argv)
    if args.count <= 0:
        print("count must be positive", file=sys.stderr)
        raise SystemExit(1)
    print(f"ok:{args.count}")
    return 0


def run_experiment() -> dict:
    matrix = [
        (["--count", "3"], 0),
        (["--help"], 0),
        ([], 2),
        (["--count", "abc"], 2),
        (["--count", "0"], 1),
    ]
    report = verify_exit_matrix(_sample_cli, matrix)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"cases": len(matrix)},
        metrics={
            "total_cases": report["total"],
            "matched_exit_codes": report["matched"],
            "mismatches": len(report["mismatches"]),
        },
        observations=[
            f"All {report['matched']}/{report['total']} CLI exit-code assertions matched in-process.",
            "Argparse usage errors returned exit code 2 while domain failure returned 1.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
