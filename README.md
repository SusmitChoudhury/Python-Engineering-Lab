<div align="center">

<a href="https://python-engineering-lab.netlify.app/">
  <img src="docs/assets/logo.svg" alt="Python Engineering Lab Gen-Z Logo" width="136" />
</a>

<br/>

<a href="https://python-engineering-lab.netlify.app/">
  <img src="docs/assets/banner.svg" alt="Python Engineering Lab Animated Banner" width="100%" />
</a>

<br/><br/>

[![Open Live Dashboard](https://img.shields.io/badge/LIVE%20DASHBOARD-python--engineering--lab.netlify.app-38BDF8?style=for-the-badge&logo=netlify&logoColor=070B14&labelColor=090D16)](https://python-engineering-lab.netlify.app/)
[![GitHub Repo](https://img.shields.io/badge/GITHUB-SusmitChoudhury%2FPython--Engineering--Lab-FFFFFF?style=for-the-badge&logo=github&logoColor=FFFFFF&labelColor=090D16)](https://github.com/SusmitChoudhury/Python-Engineering-Lab)
[![CI Status](https://img.shields.io/github/actions/workflow/status/SusmitChoudhury/Python-Engineering-Lab/ci.yml?branch=main&style=for-the-badge&logo=githubactions&logoColor=FFD60A&label=CI%20PIPELINE&labelColor=090D16&color=FFD60A)](https://github.com/SusmitChoudhury/Python-Engineering-Lab/actions/workflows/ci.yml)
[![Daily Lab](https://img.shields.io/github/actions/workflow/status/SusmitChoudhury/Python-Engineering-Lab/daily-lab.yml?branch=main&style=for-the-badge&logo=clockify&logoColor=FFFFFF&label=DAILY%2009%3A17%20IST&labelColor=FF3B30&color=FFFFFF)](https://github.com/SusmitChoudhury/Python-Engineering-Lab/actions/workflows/daily-lab.yml)
[![License: MIT](https://img.shields.io/badge/LICENSE-MIT-FF3B30?style=for-the-badge&logo=opensourceinitiative&logoColor=FFFFFF&labelColor=090D16)](LICENSE)

<br/>

<!-- Dynamic Live Counts sourced directly from web/public/data/overview.json -->
[![Total Experiments](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FSusmitChoudhury%2FPython-Engineering-Lab%2Fmain%2Fweb%2Fpublic%2Fdata%2Foverview.json&query=%24.metrics.total_experiments&label=EXPERIMENTS&color=38BDF8&labelColor=090D16&style=flat-square&logo=python&logoColor=FFD60A)](https://python-engineering-lab.netlify.app/experiments/)
[![Completed Experiments](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FSusmitChoudhury%2FPython-Engineering-Lab%2Fmain%2Fweb%2Fpublic%2Fdata%2Foverview.json&query=%24.metrics.completed_experiments&label=COMPLETED&color=FFD60A&labelColor=090D16&style=flat-square&logo=checkmarx&logoColor=38BDF8)](https://python-engineering-lab.netlify.app/history/)
[![Pending Queue](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FSusmitChoudhury%2FPython-Engineering-Lab%2Fmain%2Fweb%2Fpublic%2Fdata%2Foverview.json&query=%24.metrics.pending_experiments&label=PENDING%20QUEUE&color=FFFFFF&labelColor=090D16&style=flat-square&logo=buffer&logoColor=FF3B30)](https://python-engineering-lab.netlify.app/automation/)
[![Success Rate](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FSusmitChoudhury%2FPython-Engineering-Lab%2Fmain%2Fweb%2Fpublic%2Fdata%2Foverview.json&query=%24.metrics.success_rate_pct&suffix=%25&label=SUCCESS%20RATE&color=38BDF8&labelColor=090D16&style=flat-square)](https://python-engineering-lab.netlify.app/history/)
[![Benchmark Suites](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FSusmitChoudhury%2FPython-Engineering-Lab%2Fmain%2Fweb%2Fpublic%2Fdata%2Foverview.json&query=%24.metrics.benchmark_suites&label=BENCHMARKS&color=FF3B30&labelColor=090D16&style=flat-square&logo=speedtest&logoColor=FFFFFF)](https://python-engineering-lab.netlify.app/benchmarks/)
[![Last Sync](https://img.shields.io/github/last-commit/SusmitChoudhury/Python-Engineering-Lab?style=flat-square&color=FFD60A&labelColor=090D16&label=LAST%20SYNC&logo=git&logoColor=FFFFFF)](https://github.com/SusmitChoudhury/Python-Engineering-Lab/commits/main)

**An autonomous Python engineering, verification, benchmarking & technical reporting platform.**  
Runs **daily (Mon–Sun) at 09:17 IST (`47 3 * * *` UTC)** via GitHub Actions — executing real Python modules, running `pytest`, recording benchmarks, generating reports, opening bot pull requests, sending Gmail summaries, and publishing a static dashboard on **Netlify**.

[**Explore Live Dashboard →**](https://python-engineering-lab.netlify.app/) · [**Browse Experiments →**](experiments/) · [**Read Daily Reports →**](reports/daily/) · [**Architecture →**](docs/ARCHITECTURE.md)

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
| Registry Completed | 9 |
| Registry Pending | 363 |
| Registry Failed | 0 |
| Recorded Executions | 9 |
| Successful Runs | 9 |
| Failed Runs | 0 |
| Tests Passed (Executed Runs) | 10 |
| Last Synced (UTC) | `2026-12-25` |
<!-- LAB_STATUS_END -->

</details>

---

## Technology Stack

<div align="center">

### Python Engineering & Verification Engine
![Python 3.12+](https://img.shields.io/badge/Python%203.12%2B-38BDF8?style=for-the-badge&logo=python&logoColor=090D16)
![Pytest](https://img.shields.io/badge/Pytest-FFD60A?style=for-the-badge&logo=pytest&logoColor=090D16)
![NumPy](https://img.shields.io/badge/NumPy-090D16?style=for-the-badge&logo=numpy&logoColor=38BDF8)
![Pandas](https://img.shields.io/badge/Pandas-FF3B30?style=for-the-badge&logo=pandas&logoColor=FFFFFF)
![Matplotlib](https://img.shields.io/badge/Matplotlib-FFFFFF?style=for-the-badge&logo=plotly&logoColor=FF3B30)
![Ruff](https://img.shields.io/badge/Ruff-FFD60A?style=for-the-badge&logo=ruff&logoColor=090D16)
![MyPy](https://img.shields.io/badge/MyPy-38BDF8?style=for-the-badge&logo=python&logoColor=FFFFFF)
![PyYAML](https://img.shields.io/badge/PyYAML-FF3B30?style=for-the-badge&logo=yaml&logoColor=FFFFFF)
![Pygame](https://img.shields.io/badge/Pygame-Live%20Visualizer-15803D?style=for-the-badge&logo=python&logoColor=FFD60A)

### Dashboard, Automation & Hosting
![Next.js 15](https://img.shields.io/badge/Next.js%2015-090D16?style=for-the-badge&logo=nextdotjs&logoColor=FFFFFF)
![TypeScript](https://img.shields.io/badge/TypeScript-38BDF8?style=for-the-badge&logo=typescript&logoColor=090D16)
![Tailwind CSS](https://img.shields.io/badge/Tailwind%20CSS-FFFFFF?style=for-the-badge&logo=tailwindcss&logoColor=0284C7)
![Recharts](https://img.shields.io/badge/Recharts-FFD60A?style=for-the-badge&logo=chartdotjs&logoColor=090D16)
![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-FF3B30?style=for-the-badge&logo=githubactions&logoColor=FFFFFF)
![Netlify](https://img.shields.io/badge/Netlify-38BDF8?style=for-the-badge&logo=netlify&logoColor=090D16)
![Gmail SMTP](https://img.shields.io/badge/Gmail%20SMTP-FF3B30?style=for-the-badge&logo=gmail&logoColor=FFFFFF)

</div>

---

## Pygame Live Visualizer Preview

Rendered natively via **Pygame** (`python -m lab animate`) showing the 5-stage autonomous workflow and real measured algorithm speed race:

<div align="center">
  <img src="docs/assets/pygame_preview.gif" alt="Pygame Autonomous Pipeline and Speed Race Preview" width="90%" />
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
│   ├── assets/              # Gen-Z logo.svg, animated banner.svg & telemetry.svg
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
