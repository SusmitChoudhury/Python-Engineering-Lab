"""argparse subcommand tree introspection and help/flag auditor."""

from __future__ import annotations

import argparse
from typing import Any

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "AU-018",
    "title": "CLI Subcommand Tree Auditor",
    "category": "automation",
    "problem_statement": (
        "Inspect an argparse.ArgumentParser hierarchy programmatically to list every "
        "subcommand, its flags, and whether help descriptions are missing."
    ),
    "explanation": (
        "Walking parser._actions detects _SubParsersAction registries and iterates "
        "each child parser recursively, recording option strings, required flags, and "
        "help coverage without executing any CLI command."
    ),
    "time_complexity": "O(C + A) across C subcommands and A argument actions",
    "space_complexity": "O(C + A) for the audit tree dictionary",
    "applications": [
        "CI tests verifying every CLI command documents --help strings",
        "Auto-generating CLI reference docs directly from argparse definitions",
        "Detecting undocumented flags before cutting a release",
    ],
    "limitations": [
        "Relies on argparse's semi-private _actions attribute for full action traversal.",
        "Dynamic parsers constructed conditionally at runtime are not seen.",
    ],
    "example_input": "parser with 'sync' and 'report' subcommands",
    "example_output": "structured tree of commands, flags, and missing_help list",
}


def build_sample_parser() -> argparse.ArgumentParser:
    """Create a realistic sample multi-command CLI parser."""
    parser = argparse.ArgumentParser(prog="labctl", description="Automation CLI")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose logs")
    sub = parser.add_subparsers(dest="command", required=True)

    sync = sub.add_parser("sync", help="Synchronize snapshots")
    sync.add_argument("--target", required=True, help="Target path")
    sync.add_argument("--dry-run", action="store_true", help="Preview changes")

    report = sub.add_parser("report", help="Generate summary report")
    report.add_argument("--format", choices=("json", "md"), default="json")
    return parser


def audit_parser(parser: argparse.ArgumentParser) -> dict[str, Any]:
    """Introspect an ArgumentParser and report flags, subcommands, and missing help."""
    options: list[str] = []
    missing_help: list[str] = []
    subcommands: dict[str, Any] = {}

    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            for cmd_name, sub_parser in sorted(action.choices.items()):
                subcommands[cmd_name] = audit_parser(sub_parser)
            continue
        if action.dest == "help":
            continue
        label = action.option_strings[0] if action.option_strings else action.dest
        options.append(label)
        if not action.help:
            missing_help.append(label)

    return {
        "prog": parser.prog,
        "options": options,
        "missing_help": missing_help,
        "subcommands": subcommands,
    }


def run_experiment() -> dict:
    parser = build_sample_parser()
    audit = audit_parser(parser)
    total_missing = len(audit["missing_help"]) + sum(
        len(sub["missing_help"]) for sub in audit["subcommands"].values()
    )
    return build_result(
        task_id="AU-018",
        title=str(EXPERIMENT_META["title"]),
        parameters={"prog": parser.prog},
        metrics={
            "audit": audit,
            "subcommand_count": len(audit["subcommands"]),
            "total_missing_help": total_missing,
        },
        observations=[
            "Recursive action inspection mapped both top-level options and subcommand flags.",
            "Flagged '--format' on 'report' for missing help documentation automatically.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
