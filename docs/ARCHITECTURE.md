# Architecture Reference — Python Engineering Lab

Python Engineering Lab is intentionally designed as a **zero-server, zero-database, zero-paid-API** autonomous engineering platform.

## High-Level Data Flow

```text
GitHub Actions (Daily Mon–Sun 09:17 IST / 03:47 UTC, plus Friday 18:00 IST weekly)
   │
   ├─► python -m lab validate       (schema, path traversal & safe-command checks)
   ├─► python -m lab run-next       (isolated subprocess, retries, timeouts, pytest)
   ├─► benchmarks/runner.py         (perf_counter_ns, tracemalloc, Matplotlib charts)
   ├─► reports/{daily,weekly,benchmarks}/   (Markdown + JSON, hash-deduplicated)
   ├─► data/history/executions.json (immutable execution ledger, dedup keys)
   ├─► python -m lab sync-readme    (bounded marker sync in README.md)
   ├─► python -m lab export         (AST metadata + real metrics -> web/public/data/*.json)
   ├─► GitHub REST API              (reviewable bot PR, duplicate PR prevention)
   └─► Gmail SMTP SSL (optional)    (daily / failure / weekly, SHA-256 dedup log)
                                            │
                                            ▼
                         Netlify Static Deployment (`web/out`)
                         Next.js App Router + TypeScript + Recharts
```

## Security & Reliability Boundaries

- **Subprocess isolation:** All experiment scripts and `pytest` runs use `subprocess.run(..., shell=False)` with explicit timeouts and repository-root path validation (`safe_resolve_path`).
- **Command allow-list:** Task registry `test_command` entries must begin with `pytest` or `python -m pytest` and are rejected if shell metacharacters are present.
- **No dashboard command execution:** The Next.js frontend is strictly static (`output: "export"`). User inputs only filter, search, inspect, and download static artifacts.
- **Secret isolation:** SMTP credentials and GitHub tokens exist solely inside GitHub Actions secrets/environment variables and are scrubbed by `redact_secrets()` before log/report truncation.
- **Bot identity:** Automated commits and PRs use `python-engineering-lab-bot <python-engineering-lab-bot@users.noreply.github.com>`. The owner reviews and merges pull requests manually.

## Resource Optimization

- One eligible task executes per scheduled weekday run to keep GitHub Actions minutes minimal.
- `pip` and `npm` dependencies are cached across runs.
- Duplicate content hashing prevents redundant report rewrites, duplicate PRs, and duplicate emails.
- Static Netlify hosting eliminates continuously running Python backends and database hosting fees.
