# Python Engineering Lab

An autonomous Python engineering, benchmarking, automated testing, and technical reporting platform. Scheduled GitHub Actions workflows execute one verified experiment every day (Monday–Sunday), record repeatable benchmarks, generate Markdown/JSON technical reports, open reviewable pull requests under a dedicated bot identity, and export static JSON datasets for a Netlify-hosted Next.js dashboard.

## Live Verified Status

<!-- LAB_STATUS_START -->
| Metric | Measured Value |
| --- | ---: |
| Total Registered Experiments | 372 |
| Registry Completed | 7 |
| Registry Pending | 365 |
| Registry Failed | 0 |
| Recorded Executions | 7 |
| Successful Runs | 7 |
| Failed Runs | 0 |
| Tests Passed (Executed Runs) | 8 |
| Last Synced (UTC) | `2026-12-23` |
<!-- LAB_STATUS_END -->

## Key Features

- **372 Curated Python Experiments** across **12 engineering domains** (31 per domain): Data Structures, Algorithms, Python Internals, Automation, Data Engineering, Machine Learning Engineering, Systems & Networking, Security & Cryptography, Numerical & Scientific Computing, Software Architecture & Patterns, Testing & Code Quality, and Text, NLP & Storage Engines — a full **365-day** queue remaining after the initial 7 verified runs.
- **Autonomous Task Execution Engine (`lab/`)** with YAML registry validation, priority scheduling, retry handling, execution timeouts, same-day deduplication, failure logging, and atomic state persistence.
- **Repeatable Benchmark Engine (`benchmarks/`)** measuring wall-clock latency (`perf_counter_ns`), peak Python heap allocation (`tracemalloc`), throughput, and relative speedups, complete with editorial Matplotlib charts.
- **Structured Report Generator** producing deduplicated Markdown and JSON reports under `reports/daily/`, `reports/weekly/`, and `reports/benchmarks/`.
- **Editorial Engineering Dashboard (`web/`)** built with Next.js, TypeScript, Tailwind CSS, and Recharts, exported statically for Netlify with zero runtime backend required.
- **Scheduled GitHub Automation** running daily (Monday–Sunday) at **09:17 IST** (`47 3 * * *` UTC) plus weekly Friday consolidation at **18:00 IST** (`30 12 * * 5` UTC).
- **Optional Gmail SMTP Notifications** for daily completed runs, immediate pipeline/test failures, and weekly digests—gracefully disabled when secrets are not configured.
- **Reviewable GitHub PR Workflow** authored by `python-engineering-lab-bot` with duplicate PR prevention and zero empty commits or contribution-graph manipulation.

## Architecture Overview

```text
config/task_registry.yaml  ──►  lab.executor (subprocess, timeout, retries, pytest)
                                      │
                                      ├──► benchmarks/ (timing + memory + PNG charts)
                                      ├──► reports/ (Markdown + JSON)
                                      ├──► data/history/executions.json
                                      ├──► lab.readme_sync (README status table)
                                      ├──► lab.exporter ──► web/public/data/*.json
                                      ├──► lab.github_integration (bot PR)
                                      └──► lab.notifier (optional Gmail SMTP)
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for security boundaries, subprocess hardening, and data flow details.

## Technology Stack

| Layer | Technologies |
| --- | --- |
| Backend / Engine | Python 3.12+, Pytest, NumPy, Pandas, Matplotlib, PyYAML, Requests, Ruff, MyPy |
| Frontend Dashboard | Next.js (App Router, Static Export), TypeScript, Tailwind CSS, Recharts |
| Automation | GitHub Actions, GitHub REST API |
| Hosting | GitHub (source + scheduled compute), Netlify (static frontend `web/out`) |

## Repository Structure

```text
.
├── .github/workflows/       # daily-lab.yml, weekly-summary.yml, ci.yml
├── benchmarks/              # Comparative benchmark suites and runner registry
├── config/                  # lab_config.json & task_registry.yaml (372 tasks)
├── data/
│   ├── fixtures/            # Deterministic CSV, JSON, and log fixtures
│   └── history/             # Real execution ledger and hashed notification log
├── docs/                    # Architecture reference
├── experiments/             # 12 domains, 372 real documented Python modules
├── lab/                     # Autonomous engine package & CLI (`python -m lab`)
├── reports/                 # Generated daily, weekly, and benchmark reports
├── tests/                   # Comprehensive pytest suite for engine + library
├── web/                     # Next.js static dashboard (exported to web/out)
├── netlify.toml             # Netlify build & header configuration
├── pyproject.toml           # Project metadata, Ruff, MyPy, Pytest config
├── requirements.txt         # Runtime + test dependencies
└── requirements-dev.txt     # Linting & typing tools
```

## Dashboard Sections

- **Overview** — real KPI counts, category completion breakdown, recent activity feed, and latest benchmark summaries.
- **Experiment Library** — searchable, category-filterable catalog displaying full source code, problem statements, complexity analysis, applications, limitations, and latest test results.
- **Automation Centre** — live IST/UTC next-run calculation, execution queue, recent history, failed tasks, and manual workflow instructions.
- **Benchmark Centre** — interactive Recharts latency and peak-memory comparisons alongside Matplotlib charts and environment metadata.
- **Reports** — browse, preview, and download real daily, weekly, and benchmark Markdown reports.
- **Execution History** — filterable audit ledger of every recorded run with exit codes, durations, and error details.
- **Documentation** — embedded README, architecture reference, and contribution guidelines.
- **Settings** — schedule metadata, notification secret configuration status (read-only booleans, zero credentials exposed), and local UI preferences.

## Local Installation & Execution

### Prerequisites
- Python 3.12+ (compatible with 3.11+ locally where tested)
- Node.js 22+ and npm (for the dashboard)

### 1. Set up Python environment
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
```

### 2. Validate, test, and run the lab CLI
```bash
python -m lab validate
pytest -v
python -m lab status
python -m lab run-next --dry-run
python -m lab run-next --trigger manual
python -m lab benchmark --id ds-queue-comparison
python -m lab weekly --days 7
python -m lab sync-readme
python -m lab export
```

### 3. Build & preview the dashboard locally
```bash
cd web
npm install
npm run build      # produces static export in web/out
npm run dev        # local dev server at http://localhost:3000
```

## GitHub Actions Setup

1. Push this repository to GitHub with `main` as the default branch.
2. Under **Settings → Actions → General → Workflow permissions**, enable **Read and write permissions** and **Allow GitHub Actions to create and approve pull requests**.
3. Scheduled workflows run automatically with no external servers or Antigravity session required:
   - `daily-lab.yml`: Daily (Monday–Sunday) at **09:17 IST** (`47 3 * * *` UTC)
   - `weekly-summary.yml`: Friday at **18:00 IST** (`30 12 * * 5` UTC)
4. To trigger manually, open **Actions → Daily Python Engineering Lab → Run workflow**.
5. Review and merge bot pull requests (`lab/task-*` and `lab/weekly-*`). Owner-reviewed merges maintain an honest, consistent engineering history without empty commits or impersonation.

## Gmail Notification Configuration (Optional)

Add these repository secrets under **Settings → Secrets and variables → Actions**:

| Secret Name | Description |
| --- | --- |
| `LAB_EMAIL_ADDRESS` | Sender Gmail address |
| `LAB_EMAIL_APP_PASSWORD` | 16-character Gmail App Password (requires 2FA enabled) |
| `LAB_NOTIFICATION_RECIPIENT` | Destination email address for alerts/digests |

If omitted, the lab continues executing normally and records `not_configured` without throwing errors or exposing credentials.

## Netlify Deployment

1. In Netlify, choose **Add new site → Import an existing project** and connect your GitHub repository.
2. Netlify reads `netlify.toml` automatically:
   - **Base directory:** `web`
   - **Build command:** `npm run build`
   - **Publish directory:** `out` (`web/out`)
3. Trigger a deploy. No backend server, database, or secret environment variables are required on Netlify—static JSON data updates whenever approved PRs merge into `main`.

## Troubleshooting

- **`GITHUB_TOKEN` cannot create PRs:** Confirm *Allow GitHub Actions to create and approve pull requests* is enabled in repository settings.
- **Same-day re-run returns `noop`:** Duplicate protection prevents executing the same task twice in one UTC day. Use `python -m lab run-next --force` locally if intentionally testing.
- **SMTP login fails:** Standard Gmail account passwords are rejected; generate a Gmail App Password under Google Account Security.
- **Charts missing in dashboard:** Run `python -m lab export` to copy `reports/benchmarks/*.png` into `web/public/charts/` before building `web/`.

## Screenshots

Run `cd web && npm run dev` after `python -m lab export` to inspect the live rendered workspace locally. Static export builds directly from `web/public/data/*.json` (generated from actual executions—zero mocked statistics).

## Contributing & License

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines. Released under the [MIT License](LICENSE).
