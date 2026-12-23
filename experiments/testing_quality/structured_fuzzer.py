"""Grammar-guided deterministic fuzz generator for structured inputs."""

from __future__ import annotations

import random

from experiments._base import build_result, emit_json

EXPERIMENT_META = {
    "id": "TQ-004",
    "title": "Structured Fuzzer",
    "category": "testing_quality",
    "problem_statement": (
        "Generate syntactically valid structured test strings from a context-free grammar "
        "with bounded recursion depth and deterministic random seeding."
    ),
    "explanation": (
        "Naive byte fuzzing wastes most inputs on syntax rejections. Grammar-guided "
        "fuzzing expands non-terminals into valid expressions or payloads so deeper "
        "semantic stages such as evaluators and planners receive high-yield inputs."
    ),
    "time_complexity": "O(L) per generated string of length L",
    "space_complexity": "O(D + L) recursion stack plus output tokens",
    "applications": [
        "Stress-testing arithmetic parsers and DSL compilers",
        "Generating realistic JSON or query-language smoke payloads",
        "Reproducing fuzz crashes cleanly from a single integer seed",
    ],
    "limitations": [
        "Deep recursion requires fallback to terminal productions.",
        "Pure CFG expansion does not enforce semantic invariants like type rules.",
    ],
    "example_input": "Arithmetic expression CFG, count=40, max_depth=4, seed=7",
    "example_output": "40 valid arithmetic expressions with parse success rate",
}

type Grammar = dict[str, list[list[str]]]


def generate_from_grammar(
    grammar: Grammar,
    start: str,
    rng: random.Random,
    *,
    max_depth: int = 4,
) -> str:
    """Expand start symbol into a single space-joined string within max_depth."""

    def _expand(symbol: str, depth: int) -> list[str]:
        if symbol not in grammar:
            return [symbol]
        productions = grammar[symbol]
        if depth >= max_depth:
            terminals = [p for p in productions if all(tok not in grammar for tok in p)]
            choice = rng.choice(terminals) if terminals else min(productions, key=len)
        else:
            choice = rng.choice(productions)
        out: list[str] = []
        for tok in choice:
            out.extend(_expand(tok, depth + 1))
        return out

    return " ".join(_expand(start, 0))


def fuzz_corpus(
    grammar: Grammar,
    start: str,
    *,
    count: int = 40,
    max_depth: int = 4,
    seed: int = 7,
) -> list[str]:
    """Generate count deterministic samples from the provided CFG."""
    rng = random.Random(seed)
    return [generate_from_grammar(grammar, start, rng, max_depth=max_depth) for _ in range(count)]


def run_experiment() -> dict:
    grammar: Grammar = {
        "<expr>": [["<term>"], ["<expr>", "+", "<term>"], ["<expr>", "-", "<term>"]],
        "<term>": [["<num>"], ["(", "<expr>", ")"]],
        "<num>": [["1"], ["2"], ["3"], ["7"], ["9"]],
    }
    samples = fuzz_corpus(grammar, "<expr>", count=40, max_depth=4, seed=7)
    unique_count = len(set(samples))
    valid_eval = 0
    for expr in samples:
        try:
            val = eval(expr, {"__builtins__": {}}, {})
            if isinstance(val, int):
                valid_eval += 1
        except Exception:
            pass
    avg_len = round(sum(len(s) for s in samples) / len(samples), 2)
    return build_result(
        task_id=EXPERIMENT_META["id"],
        title=EXPERIMENT_META["title"],
        parameters={"count": 40, "max_depth": 4, "seed": 7},
        metrics={
            "generated": len(samples),
            "unique_samples": unique_count,
            "valid_expressions": valid_eval,
            "avg_length_chars": avg_len,
        },
        observations=[
            f"All {valid_eval}/{len(samples)} generated arithmetic expressions parsed and evaluated cleanly.",
            f"Produced {unique_count} distinct expressions averaging {avg_len} characters.",
        ],
        limitations=list(EXPERIMENT_META["limitations"]),
    )


if __name__ == "__main__":
    emit_json(run_experiment())
