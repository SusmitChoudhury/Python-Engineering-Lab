# Contributing to Python Engineering Lab

Thank you for contributing genuine, well-tested Python engineering work.

## Core Principles

1. **Substance over volume:** Every experiment must solve a real engineering problem with working code, documented complexity, practical applications, explicit limitations, and deterministic unit tests.
2. **Real measurements only:** Never fabricate benchmark values, test metrics, or dashboard counts. All reported numbers must come directly from `lab` execution.
3. **No artificial activity:** Do not submit empty commits, automated filler edits, or cosmetic churn designed to inflate contribution graphs.
4. **Safety first:** Never commit credentials, SMTP passwords, tokens, or personal email addresses. Use GitHub Actions secrets exclusively.

## Adding a New Experiment

1. Choose the appropriate domain package under `experiments/` (12 domains):
   - `data_structures`
   - `algorithms`
   - `python_internals`
   - `automation`
   - `data_engineering`
   - `ml_engineering`
   - `systems_networking`
   - `security_cryptography`
   - `numerical_scientific`
   - `software_architecture`
   - `testing_quality`
   - `text_nlp_databases`
2. Include `EXPERIMENT_META` with `id`, `title`, `category`, `problem_statement`, `explanation`, `time_complexity`, `space_complexity`, `applications`, `limitations`, `example_input`, and `example_output`.
3. Implement `run_experiment()` returning a structured JSON payload via `experiments._base.build_result(...)` and guard CLI execution with `if __name__ == "__main__": emit_json(run_experiment())`.
4. Add unit tests in the matching `tests/test_<category>.py` file.
5. Register the task in `config/task_registry.yaml` with a unique ID, safe `pytest` command, and realistic priority/timeout.
6. Run local verification:
   ```bash
   python -m lab validate
   pytest -v
   ruff check lab experiments benchmarks tests
   mypy lab
   python -m lab export
   ```

## Pull Request Workflow

Automated daily runs submit pull requests under the `python-engineering-lab-bot` identity. The repository owner reviews diffs, checks test/benchmark evidence, and merges approved changes into `main`.
