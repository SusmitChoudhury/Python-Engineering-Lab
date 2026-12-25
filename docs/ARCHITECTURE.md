# Architecture Reference — Python Engineering Lab

Python Engineering Lab is intentionally designed as a **zero-server, zero-database, zero-paid-API** autonomous software engineering platform.

## High-Level Data Flow

```text
GitHub Actions (Daily Mon–Sun 09:17 IST / 03:47 UTC, plus Friday 18:00 IST weekly)
   │
   ├─► python -m lab validate       (schema, path traversal & safe-command checks)
   ├─► python -m lab run-next       (isolated subprocess, retries, timeouts, pytest)
   ├─► benchmarks/runner.py         (perf_counter_ns, tracemalloc, Matplotlib charts)
   ├─► reports/{daily,weekly,benchmarks}/   (Markdown + JSON, hash-deduplicated)
   ├─► data/history/executions.json (immutable execution ledger, dedup keys)
   ├─► python -m lab sync-readme    (bounded marker sync + animated telemetry SVG)
   ├─► python -m lab export         (AST metadata + real metrics -> web/public/data/*.json)
   ├─► GitHub REST API              (reviewable bot PR, duplicate PR prevention)
   └─► Gmail SMTP SSL (optional)    (daily / failure / weekly, SHA-256 dedup log)
                                            │
                                            ▼
                         Netlify Static Deployment (`web/out`)
                         Next.js App Router + TypeScript + Recharts
```

## Task Selection & Scheduling Logic

1. **Registry Validation:** `validate_registry()` enforces `^[A-Z]{2,5}-\d{3}$` IDs, unique scripts, priority bounds (`1–1000`), retry bounds (`0–5`), timeout bounds (`5–600s`), repository-root path confinement, and a `pytest` command allow-list.
2. **Same-Day Deduplication:** `run_next_eligible()` inspects `data/history/executions.json` (`get_dedup_keys()`) and excludes any `<TASK_ID>:<YYYY-MM-DD>` already attempted on the current UTC day (unless overridden locally via `--force`).
3. **Result-Aware Eligibility:**
   - `pending` tasks are always eligible.
   - `failed` tasks from earlier runs remain eligible while `attempts <= max_retries` (default `2`), allowing automatic recovery on subsequent runs.
   - `completed` tasks and exhausted failures (`attempts > max_retries`) are skipped.
4. **Deterministic Priority Queue:** Eligible candidates are sorted by `(priority, 0 if status == "pending" else 1, category_rank, task.id)`. Registry priorities `1–372` are interleaved round-robin across all 12 engineering domains.

## Failure Handling, Retries & Recovery

- **In-Run Retries:** Non-zero exit codes, timeouts (`exit 124`), or OS errors trigger retries up to `max_retries + 1` attempts with capped backoff (`min(retry_backoff_seconds * attempts, 10.0)`).
- **Multi-Gate Verification:** Even when an experiment script exits `0`, its stdout JSON must pass `expected_output` validation, followed by `pytest` verification and optional benchmark execution before `status` can become `"completed"`.
- **Failure Isolation:** Failed tasks stay `status: "failed"`, record redacted error context (`last_error`), write daily failure reports and execution ledger entries, upload 30-day workflow artifacts, skip PR creation so `main` remains clean, and trigger `python -m lab notify --kind failure --stage <stage>`.

## Security & Reliability Boundaries

- **Subprocess isolation:** All experiment scripts and `pytest` runs execute via `subprocess.run(..., shell=False)` with explicit timeouts and `safe_resolve_path()` confinement to `REPO_ROOT`.
- **Command allow-list:** Task `test_command` entries must invoke `pytest` or `python -m pytest` with zero shell metacharacters.
- **No dashboard command execution:** The Next.js frontend compiles to static HTML/JS (`output: "export"`). Browser inputs only filter, inspect, and download exported static JSON/Markdown assets.
- **Secret isolation:** SMTP credentials and GitHub tokens live exclusively in GitHub Actions secrets/environment variables and are stripped by `redact_secrets()` before persisting logs or reports.
- **Atomic writes & bot identity:** Critical YAML/JSON/Markdown updates use atomic temp-file replacement (`atomic_write_text` / `atomic_write_json`). Automated commits/PRs run as `python-engineering-lab-bot <python-engineering-lab-bot@users.noreply.github.com>` for owner review.

## Resource Optimization

- One eligible task runs per scheduled daily cycle (`09:17 IST`), keeping GitHub Actions compute minimal.
- `pip` and `npm` dependencies are cached across CI/workflow executions.
- Content hashing and same-day dedup keys eliminate duplicate reports, PRs, and notification emails.
- Static Netlify hosting eliminates continuous Python backend servers and managed database costs.
