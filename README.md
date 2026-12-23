<div align="center">

<a href="https://python-engineering-lab.netlify.app/">
  <img src="docs/assets/banner.svg" alt="Python Engineering Lab Banner" width="100%" />
</a>

<br/><br/>

[![Open Live Dashboard](https://img.shields.io/badge/LIVE%20DASHBOARD-python--engineering--lab.netlify.app-2C4A3A?style=for-the-badge&logo=netlify&logoColor=white)](https://python-engineering-lab.netlify.app/)
[![CI Status](https://img.shields.io/github/actions/workflow/status/SusmitChoudhury/Python-Engineering-Lab/ci.yml?branch=main&style=for-the-badge&logo=githubactions&logoColor=white&label=CI%20Pipeline)](https://github.com/SusmitChoudhury/Python-Engineering-Lab/actions/workflows/ci.yml)
[![Daily Lab](https://img.shields.io/github/actions/workflow/status/SusmitChoudhury/Python-Engineering-Lab/daily-lab.yml?branch=main&style=for-the-badge&logo=clockify&logoColor=white&label=Daily%2009%3A17%20IST)](https://github.com/SusmitChoudhury/Python-Engineering-Lab/actions/workflows/daily-lab.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-A15B3E?style=for-the-badge&logo=opensourceinitiative&logoColor=white)](LICENSE)

<br/>

<!-- Dynamic Live Counts sourced directly from web/public/data/overview.json -->
[![Total Experiments](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FSusmitChoudhury%2FPython-Engineering-Lab%2Fmain%2Fweb%2Fpublic%2Fdata%2Foverview.json&query=%24.metrics.total_experiments&label=Experiments&color=2C4A3A&style=flat-square&logo=python&logoColor=white)](https://python-engineering-lab.netlify.app/experiments/)
[![Completed Experiments](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FSusmitChoudhury%2FPython-Engineering-Lab%2Fmain%2Fweb%2Fpublic%2Fdata%2Foverview.json&query=%24.metrics.completed_experiments&label=Completed&color=3E6B48&style=flat-square&logo=checkmarx&logoColor=white)](https://python-engineering-lab.netlify.app/history/)
[![Pending Queue](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FSusmitChoudhury%2FPython-Engineering-Lab%2Fmain%2Fweb%2Fpublic%2Fdata%2Foverview.json&query=%24.metrics.pending_experiments&label=Pending%20Queue&color=667047&style=flat-square&logo=buffer&logoColor=white)](https://python-engineering-lab.netlify.app/automation/)
[![Success Rate](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FSusmitChoudhury%2FPython-Engineering-Lab%2Fmain%2Fweb%2Fpublic%2Fdata%2Foverview.json&query=%24.metrics.success_rate_pct&suffix=%25&label=Run%20Success%20Rate&color=2E7D32&style=flat-square)](https://python-engineering-lab.netlify.app/history/)
[![Benchmark Suites](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FSusmitChoudhury%2FPython-Engineering-Lab%2Fmain%2Fweb%2Fpublic%2Fdata%2Foverview.json&query=%24.metrics.benchmark_suites&label=Benchmark%20Suites&color=9E5338&style=flat-square&logo=speedtest&logoColor=white)](https://python-engineering-lab.netlify.app/benchmarks/)
[![Last Sync](https://img.shields.io/github/last-commit/SusmitChoudhury/Python-Engineering-Lab?style=flat-square&color=4A4E48&label=Last%20Updated&logo=git&logoColor=white)](https://github.com/SusmitChoudhury/Python-Engineering-Lab/commits/main)

**An autonomous Python engineering, verification, benchmarking & technical reporting platform.**  
Runs **daily (Mon–Sun) at 09:17 IST (`47 3 * * *` UTC)** via GitHub Actions — executing real Python modules, running `pytest`, recording benchmarks, generating reports, opening bot pull requests, sending Gmail summaries, and publishing a static dashboard on **Netlify**.

[Explore Live Dashboard →](https://python-engineering-lab.netlify.app/) · [Browse Experiments →](experiments/) · [Read Daily Reports →](reports/daily/) · [Architecture →](docs/ARCHITECTURE.md)

</div>

---

## Live Lab Telemetry

<div align="center">
  <img src="docs/assets/telemetry.svg" alt="Live Lab Telemetry Board" width="100%" />
</div>

<details>
<summary><b>View Markdown Synced Status Table (auto-updated by <code>python -m lab sync-readme</code>)</b></summary>

<br/>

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

</details>

---

## Technology Stack

<div align="center">

### Python Engineering & Verification Engine
![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Pytest](https://img.shields.io/badge/Pytest-Verified-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-Vectorized-013243?style=for-the-badge&logo=numpy&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-Data%20Pipelines-150458?style=for-the-badge&logo=pandas&logoColor=white)
![Matplotlib](https://img.shields.io/badge/Matplotlib-Charts-11557C?style=for-the-badge)
![Ruff](https://img.shields.io/badge/Ruff-Linter-D7FF64?style=for-the-badge&logo=ruff&logoColor=black)
![MyPy](https://img.shields.io/badge/MyPy-Type%20Checked-2A6DB2?style=for-the-badge)
![YAML](https://img.shields.io/badge/PyYAML-Task%20Registry-CB171E?style=for-the-badge&logo=yaml&logoColor=white)

### Dashboard, Automation & Hosting
![Next.js](https://img.shields.io/badge/Next.js%2015-Static%20Export-000000?style=for-the-badge&logo=nextdotjs&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-Strict-3178C6?style=for-the-badge&logo=typescript&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind%20CSS-Editorial%20UI-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)
![Recharts](https://img.shields.io/badge/Recharts-Interactive%20Charts-22B5BF?style=for-the-badge)
![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-Daily%2009%3A17%20IST-2088FF?style=for-the-badge&logo=githubactions&logoColor=white)
![Netlify](https://img.shields.io/badge/Netlify-Static%20Hosting-00C7B7?style=for-the-badge&logo=netlify&logoColor=white)
![Gmail SMTP](https://img.shields.io/badge/Gmail%20SMTP-Alerts%20%26%20Digests-EA4335?style=for-the-badge&logo=gmail&logoColor=white)

</div>

---

## Real Benchmark Previews

Every benchmark measurement is collected on real executions via `time.perf_counter_ns()` and `tracemalloc` — never hardcoded or estimated.

| Classifier Fit + Predict Latency | Search Algorithms Comparison |
| :---: | :---: |
| ![ML Classifier Latency](reports/benchmarks/ml-classifier-latency.png) | ![Search Comparison](reports/benchmarks/algo-search-comparison.png) |

Explore all benchmark charts, environment captures, and interactive Recharts comparisons in the **[Benchmark Centre →](https://python-engineering-lab.netlify.app/benchmarks/)**

---

## Autonomous Architecture

```mermaid
flowchart LR
    A["GitHub Actions<br/>Daily 09:17 IST (47 3 * * *)"] --> B["lab.registry<br/>Validate & Pick Next Task"]
    B --> C["lab.executor<br/>Subprocess + Timeout + Retries"]
    C --> D["pytest Verification<br/>Real Pass / Fail Counts"]
    D --> E["benchmarks/<br/>Timing + Memory + PNG Charts"]
    E --> F["lab.reporter<br/>Markdown & JSON Reports"]
    F --> G["lab.readme_sync & lab.exporter<br/>Telemetry SVG + Static JSON"]
    G --> H["python-engineering-lab-bot<br/>Opens Reviewable Pull Request"]
    H --> I["Gmail SMTP<br/>Daily / Failure / Weekly Alert"]
    H --> J["Owner Merges to main<br/>Netlify Auto-Deploys Dashboard"]
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for subprocess isolation, path traversal guards, secret redaction, and deduplication rules.

---

## 372 Experiments Across 12 Domains

Every domain holds **31 self-contained, documented, tested modules** (`experiments/<domain>/`), interleaved round-robin in [config/task_registry.yaml](config/task_registry.yaml) so daily runs cycle across every discipline.

| # | Engineering Domain | Modules | Prefix | Focus Areas |
| ---: | --- | ---: | :--- | --- |
| 1 | [Data Structures](experiments/data_structures/) | 31 | `DS-` | Stack, Ring Queue, BST, AVL, B-Tree, Trie, Segment/Fenwick Tree, Bloom Filter, HyperLogLog |
| 2 | [Algorithms](experiments/algorithms/) | 31 | `AL-` | Searching, Sorting, KMP, Rabin-Karp, A*, Dijkstra, Tarjan SCC, DP, Convex Hull |
| 3 | [Python Internals](experiments/python_internals/) | 31 | `PI-` | Descriptors, Metaclasses, Generators, `__slots__`, `contextvars`, `TaskGroup`, `memoryview`, GC |
| 4 | [Automation](experiments/automation/) | 31 | `AU-` | File Dedup, Log Analysis, Cron Parser, Circuit Breaker, Webhook HMAC, Token Bucket, DAG Runner |
| 5 | [Data Engineering](experiments/data_engineering/) | 31 | `DE-` | Pandas Cleaning, ETL, SCD Type 2, Star Schema, PSI Drift, Merge As-Of, Quality Gates |
| 6 | [ML Engineering](experiments/ml_engineering/) | 31 | `ML-` | Scalers, Ridge, LogReg, PCA, K-Means, DBSCAN, CART, Random Forest, AdaBoost, ROC/PR-AUC |
| 7 | [Systems & Networking](experiments/systems_networking/) | 31 | `SN-` | HTTP Parser, CIDR, DNS Wire Codec, Consistent Hashing, Merkle Sync, WAL, LSM, Raft Sim |
| 8 | [Security & Cryptography](experiments/security_cryptography/) | 31 | `SC-` | Constant-Time Compare, PBKDF2, TOTP, HS256 JWT, SQL AST Audit, SSRF Guard, Shamir, Nonce Replay |
| 9 | [Numerical & Scientific](experiments/numerical_scientific/) | 31 | `NS-` | Bisection, Newton, RK4 ODE, LU/Cholesky/QR, Cooley-Tukey FFT, Adam, 1D Heat Eq, Kalman |
| 10 | [Software Architecture](experiments/software_architecture/) | 31 | `SA-` | Strategy, Builder, Event Bus, Unit of Work, FSM, CQRS, Event Sourcing, Saga, SemVer, NFA Regex |
| 11 | [Testing & Code Quality](experiments/testing_quality/) | 31 | `TQ-` | Property Shrinking, Mutation Testing, Pairwise, Line Coverage, Cyclomatic/Halstead AST, Fuzzing |
| 12 | [Text, NLP & Storage](experiments/text_nlp_databases/) | 31 | `TN-` | BM25, TF-IDF, MinHash, SimHash, BWT, LZW, Varint Postings, B+-Tree Index, LRU Buffer Pool, Mini SQL |

---

## Dashboard Pages ([python-engineering-lab.netlify.app](https://python-engineering-lab.netlify.app/))

| Route | Purpose |
| --- | --- |
| [**Overview**](https://python-engineering-lab.netlify.app/) | Real KPI counters, 12-domain coverage grid, execution feed, latest benchmark charts |
| [**Experiment Library**](https://python-engineering-lab.netlify.app/experiments/) | Search & filter all 372 modules, view complexity, limitations, and lazy-loaded source code |
| [**Automation Centre**](https://python-engineering-lab.netlify.app/automation/) | Live IST/UTC countdown to next `09:17 IST` run, priority queue, failed task monitor |
| [**Benchmark Centre**](https://python-engineering-lab.netlify.app/benchmarks/) | Interactive Recharts latency/memory views, Matplotlib PNGs, raw tables & environment info |
| [**Reports**](https://python-engineering-lab.netlify.app/reports/) | Browse and download generated Daily, Weekly, and Benchmark Markdown reports |
| [**Execution History**](https://python-engineering-lab.netlify.app/history/) | Filterable run audit ledger with exit codes, test counts, durations & error details |
| [**Documentation**](https://python-engineering-lab.netlify.app/docs/) | Rendered README, Architecture Reference, and Contributing Guidelines |
| [**Settings**](https://python-engineering-lab.netlify.app/settings/) | Non-secret notification config status, schedule metadata & local display preferences |

---

<details>
<summary><b>Repository Structure & Setup Guides (Local CLI, GitHub Actions, Gmail Alerts, Netlify, Troubleshooting)</b></summary>

### Repository Structure

```text
.
├── .github/workflows/       # daily-lab.yml, weekly-summary.yml, ci.yml
├── benchmarks/              # Comparative benchmark suites and runner registry
├── config/                  # lab_config.json & task_registry.yaml (372 tasks)
├── data/
│   ├── fixtures/            # Deterministic CSV, JSON, and log fixtures
│   └── history/             # Real execution ledger and hashed notification log
├── docs/
│   ├── assets/              # Animated banner.svg & auto-synced telemetry.svg
│   └── ARCHITECTURE.md      # Security & data-flow reference
├── experiments/             # 12 domains, 372 documented Python modules
├── lab/                     # Autonomous engine package & CLI (`python -m lab`)
├── reports/                 # Generated daily, weekly, and benchmark reports
├── tests/                   # 544 automated pytest tests across engine & library
├── web/                     # Next.js static dashboard (exported to web/out)
├── netlify.toml             # Netlify build & security header configuration
├── pyproject.toml           # Ruff, MyPy, Pytest & project configuration
├── requirements.txt         # Runtime + test dependencies
└── requirements-dev.txt     # Linting & static typing dependencies
```

### Local Installation & Execution

**Prerequisites:** Python 3.12+ and Node.js 22+

```bash
# 1. Python setup
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt

# 2. Validate, test & run CLI
python -m lab validate
pytest -v
python -m lab status
python -m lab run-next --dry-run
python -m lab run-next --trigger manual
python -m lab benchmark --id ds-queue-comparison
python -m lab weekly --days 7
python -m lab sync-readme
python -m lab export

# 3. Preview dashboard locally
cd web && npm install && npm run build && npm run dev
```

### GitHub Actions Setup

1. Under **Settings → Actions → General → Workflow permissions**, enable **Read and write permissions** and **Allow GitHub Actions to create and approve pull requests**.
2. Schedules run automatically with zero local computer or Antigravity session needed:
   - `daily-lab.yml`: Daily (Monday–Sunday) at **09:17 IST** (`47 3 * * *` UTC)
   - `weekly-summary.yml`: Fridays at **18:00 IST** (`30 12 * * 5` UTC)
3. Trigger anytime via **Actions → Daily Python Engineering Lab → Run workflow**.
4. Review and merge bot PRs (`lab/task-*` and `lab/weekly-*`) into `main`.

### Optional Gmail Notifications

Add these secrets under **Settings → Secrets and variables → Actions**:

| Secret Name | Purpose |
| --- | --- |
| `LAB_EMAIL_ADDRESS` | Sender Gmail address |
| `LAB_EMAIL_APP_PASSWORD` | 16-character Gmail App Password (requires 2FA) |
| `LAB_NOTIFICATION_RECIPIENT` | Destination inbox for daily, failure & weekly alerts |

### Netlify Deployment

Import this repo into Netlify — [netlify.toml](netlify.toml) sets `base = "web"`, `command = "npm run build"`, and `publish = "out"`. No backend server or secrets are required on Netlify.

### Troubleshooting

- **`GITHUB_TOKEN` cannot create PRs:** Confirm *Allow GitHub Actions to create and approve pull requests* is checked in repo settings.
- **Same-day re-run returns `noop`:** Deduplication blocks running the same task twice in one UTC day; pass `--force` locally if testing.
- **SMTP login fails:** Use a 16-character Google App Password (normal account passwords are rejected).
- **Missing charts in dashboard:** Run `python -m lab export` before building `web/`.

</details>

---

<div align="center">

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines · Released under the [MIT License](LICENSE)

</div>
