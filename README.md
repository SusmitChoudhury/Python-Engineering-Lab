<div align="center">

<a href="https://python-engineering-lab.netlify.app/">
  <img src="docs/assets/logo.svg" alt="Python Engineering Lab Logo" width="132" />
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

**A self-running Python engineering, automated verification, comparative benchmarking, and technical telemetry platform.**  
Operates independently **7 days a week at 09:17 IST (`47 3 * * *` UTC)** on GitHub Actions — zero paid LLM APIs, zero synthetic metrics, zero always-on backend servers.

[**Live Dashboard →**](https://python-engineering-lab.netlify.app/) · [**372 Experiments →**](experiments/) · [**Benchmarks →**](https://python-engineering-lab.netlify.app/benchmarks/) · [**Daily Reports →**](reports/daily/) · [**Architecture Doc →**](docs/ARCHITECTURE.md)

</div>

---

## Live Lab Telemetry

<div align="center">
  <img src="docs/assets/telemetry.svg" alt="Live Lab Telemetry Board" width="100%" />
</div>

<details>
<summary><b>Markdown Synced Status Snapshot (auto-updated by <code>python -m lab sync-readme</code>)</b></summary>

<br/>

<!-- LAB_STATUS_START -->
| Metric | Measured Value |
| --- | ---: |
| Total Registered Experiments | 372 |
| Registry Completed | 10 |
| Registry Pending | 362 |
| Registry Failed | 0 |
| Recorded Executions | 10 |
| Successful Runs | 10 |
| Failed Runs | 0 |
| Tests Passed (Executed Runs) | 11 |
| Last Synced (UTC) | `2026-12-26` |
<!-- LAB_STATUS_END -->

</details>

---

## Table of Contents

1. [Engineering Overview & Design Philosophy](#1-engineering-overview--design-philosophy)
2. [How Everything Works End-to-End](#2-how-everything-works-end-to-end)
3. [Task Scheduling & Next-Experiment Selection](#3-task-scheduling--next-experiment-selection)
4. [Failure Handling, Retries, Timeouts & Recovery](#4-failure-handling-retries-timeouts--recovery)
5. [Security, Sandboxing & Reliability Guardrails](#5-security-sandboxing--reliability-guardrails)
6. [Technology Stack & Architectural Choices](#6-technology-stack--architectural-choices)
7. [Real Comparative Benchmarks & Pygame Visualizer](#7-real-comparative-benchmarks--pygame-visualizer)
8. [372-Module Engineering Curriculum (12 Domains)](#8-372-module-engineering-curriculum-12-domains)
9. [Live Static Dashboard (Netlify)](#9-live-static-dashboard-netlify)
10. [Repository Layout & CLI Reference](#10-repository-layout--cli-reference)
11. [Local Setup, GitHub Actions, Gmail Alerts & Troubleshooting](#11-local-setup-github-actions-gmail-alerts--troubleshooting)

---

## 1. Engineering Overview & Design Philosophy

Most automated repositories either generate empty commits or display static hardcoded dashboards. **Python Engineering Lab** is engineered as a **verifiable, zero-server continuous experimentation platform** with four strict design guarantees:

1. **Deterministic & Verifiable Code Only:** Every module in `experiments/` solves a real engineering problem, exports structured telemetry via `run_experiment()`, documents Big-O time/space complexity and limitations, and is verified by `544` automated `pytest` unit tests across `19` test modules.
2. **Zero Synthetic Metrics:** All dashboard counts, execution latencies (`time.perf_counter_ns()`), peak heap allocations (`tracemalloc`), pass rates, Markdown reports, and SVG telemetry boards originate strictly from actual recorded executions.
3. **Zero Always-On Infrastructure Cost:** GitHub Actions handles scheduled compute, Git serves as the immutable audit trail via bot Pull Requests, and **Next.js static export (`web/out`)** hosts on Netlify with **no backend API servers, databases, or paid LLM APIs**.
4. **Honest Bot Identity & Human Review:** Automated commits and Pull Requests are authored explicitly by `python-engineering-lab-bot` (`lab/task-*` and `lab/weekly-*` branches) so the repository owner reviews test results, benchmark diffs, and reports before merging into `main`.

---

## 2. How Everything Works End-to-End

```mermaid
flowchart LR
    A["GitHub Actions Cron<br/>Daily 09:17 IST (47 3 * * *)"] --> B["lab.registry<br/>Schema + Safety Validation"]
    B --> C["select_next_task()<br/>Priority + Retry + Same-Day Dedup"]
    C --> D["lab.executor<br/>Subprocess + Timeout + Schema Gate"]
    D -->|Pass| E["pytest Gate<br/>python -m pytest &lt;target&gt;"]
    D -->|Fail| F["Failure Ledger + Daily Failure MD<br/>Skip PR + Immediate Gmail Alert"]
    E -->|Tests Fail| F
    E -->|Tests Pass| G["lab.benchmark<br/>perf_counter_ns + tracemalloc + PNG"]
    G --> H["lab.reporter + readme_sync + exporter<br/>MD/JSON Reports + SVG + Web Data"]
    H --> I["lab.github_integration<br/>Bot Commit + Reviewable PR"]
    I --> J["lab.notifier (Gmail SSL)<br/>HTML Summary + Inline Chart + PR CTA"]
    I --> K["Owner Merges to main<br/>CI + Netlify Static Auto-Deploy"]
```

### Daily Execution Flow (`.github/workflows/daily-lab.yml`)

| Step | Component | What Actually Happens |
| ---: | --- | --- |
| 1 | **Trigger** | Runs automatically Monday–Sunday at **09:17 IST (`47 3 * * *` UTC)** or manually via `workflow_dispatch` (with `dry_run` and `skip_benchmark` toggles). |
| 2 | **Validate** | Runs `python -m lab validate` to check all `372` tasks in [config/task_registry.yaml](config/task_registry.yaml) for valid IDs, allowed test commands, and path safety. |
| 3 | **Select & Execute** | `python -m lab run-next` picks **1 eligible task**, executes its module in a clean subprocess, validates its JSON schema, and executes targeted `pytest` verification. |
| 4 | **Benchmark** | If the task references a `benchmark_id`, `lab/benchmark.py` runs warmup + timed iterations, measures `tracemalloc` peak memory, renders an auto-scaled 160-DPI Matplotlib PNG, and records system hardware metadata. |
| 5 | **Report & Export** | Generates daily Markdown + JSON reports under `reports/daily/`, updates `data/history/executions.json` and `config/task_registry.yaml`, refreshes [README.md](README.md) + [telemetry.svg](docs/assets/telemetry.svg), and exports static JSON datasets to `web/public/data/`. |
| 6 | **Publish Bot PR** | Commits meaningful changes as `python-engineering-lab-bot` on `lab/task-<id>-<date>` and opens (or reuses) a Pull Request with test & benchmark summaries. |
| 7 | **Notify & Deploy** | Sends a mobile-ready HTML email with embedded project/GitHub logos, benchmark PNG, and PR link. Once merged to `main`, GitHub CI runs (`ruff`, `mypy`, `pytest`, `next build`) and **Netlify** auto-deploys `web/out`. |

Additionally, `.github/workflows/weekly-summary.yml` fires every **Friday at 18:00 IST (`30 12 * * 5` UTC)** to consolidate rolling 7-day execution metrics into `reports/weekly/YYYY-Www.{md,json}`, open a weekly PR, and email a weekly engineering digest.

---

## 3. Task Scheduling & Next-Experiment Selection

**Is execution purely scheduled, or does it adapt to previous results?**  
It uses a **scheduled daily cadence combined with deterministic priority ordering and result-aware eligibility**.

Every rule is implemented transparently in [`select_next_task()`](lab/registry.py) and [`run_next_eligible()`](lab/executor.py):

1. **Same-Day Deduplication (`history.get_dedup_keys`):**
   - Reads [data/history/executions.json](data/history/executions.json) and collects every `<TASK_ID>:<YYYY-MM-DD>` executed on the current UTC date.
   - Any task already attempted today is excluded from selection so manual re-triggers or retries never create duplicate daily runs (overridable locally with `--force`).
2. **Result-Based Eligibility Filtering:**
   - `status == "completed"` → **permanently skipped** by `run-next`.
   - `status == "pending"` → **eligible**.
   - `status == "failed"` (from a previous run) → **still eligible for automatic retry** as long as `attempts <= max_retries` (default `max_retries = 2`). Once exhausted (`attempts > max_retries`), the task stops auto-running until fixed by the maintainer.
3. **Deterministic Sorting Key:**
   ```python
   candidates.sort(
       key=lambda t: (
           t.priority,                          # 1..372 round-robin interleaved across 12 domains
           0 if t.status == "pending" else 1,   # Fresh tasks tie-break ahead of retried failures
           category_rank.get(t.category, 99),   # Deterministic domain tie-break
           t.id,                                # Deterministic ID tie-break (e.g., DS-005)
       )
   )
   ```
4. **Why Round-Robin Interleaved Priorities?**  
   In [config/task_registry.yaml](config/task_registry.yaml), priorities `1..372` are interleaved domain-by-domain (`DS` → `AL` → `PI` → `AU` → `DE` → `ML` → `SN` → `SC` → `NS` → `SA` → `TQ` → `TN`), ensuring the lab makes balanced progress across all 12 engineering disciplines throughout a 365+ day cycle instead of finishing one topic before starting another.

---

## 4. Failure Handling, Retries, Timeouts & Recovery

The platform enforces **strict non-false-positive semantics**: *a broken or unverified experiment can never be marked completed.*

| Failure Scenario | Built-In System Response | Where Enforced |
| --- | --- | --- |
| **Non-zero script exit or `OSError`** | Retries in-run up to `max_retries + 1` total tries with capped backoff (`min(retry_backoff_seconds * attempts, 10.0)`s; configured in [lab_config.json](config/lab_config.json)). If still failing, records `status: "failed"`. | [`execute_task`](lab/executor.py) |
| **Infinite loop / hung process** | Enforces per-task `timeout_seconds` (`5–600s`; default `60–120s`) and `pytest_timeout_seconds: 180s`. Terminates cleanly and logs exit code `124`. | [`execute_task`](lab/executor.py) |
| **Script emits invalid/missing JSON** | Parses stdout and validates against `expected_output` (`status`, `required_keys`, `required_metric_keys`). Rejects empty or malformed contracts. | [`validate_expected_output`](lab/executor.py) |
| **`pytest` regression / failed assertion** | Even if the script exited `0`, `pytest` runs afterward via `sys.executable -m pytest`. Any failed/errored test sets `final_status = "failed"` and aborts benchmarking. | [`execute_task`](lab/executor.py) |
| **Benchmark exception** | Wraps `run_benchmark_by_id()` in error capture; benchmark crashes fail the run rather than publishing partial charts. | [`execute_task`](lab/executor.py) |
| **GitHub Actions CI / Workflow failure** | Skips branch push & PR creation (`if: status == 'completed'`) so `main` stays pristine, uploads 30-day diagnostic artifacts (`reports/`, `executions.json`), and sends an **immediate red failure email** identifying the exact failed stage (`dependency-installation`, `registry-validation`, `task-execution-or-tests`, `report-and-export`, or `github-pr-publishing`). | [daily-lab.yml](.github/workflows/daily-lab.yml), [`notify_pipeline_failure`](lab/notifier.py) |
| **GitHub API rate limits / existing PR** | Detects `X-RateLimit-Remaining == 0` cleanly and reuses any existing open PR for the same branch via `create_or_get_pull_request()` to prevent duplicate PRs. | [`GitHubClient`](lab/github_integration.py) |
| **Missing SMTP secrets** | Core lab, reports, PRs, and Netlify exports continue cleanly and report `not_configured` without throwing exceptions. | [`send_notification`](lab/notifier.py) |

---

## 5. Security, Sandboxing & Reliability Guardrails

| Control | Implementation Details |
| --- | --- |
| **No Arbitrary Command Execution** | Static frontend (`output: "export"`) has zero server execution endpoints. `validate_test_command()` restricts `test_command` strictly to `pytest` / `python -m pytest` and rejects `; \| & \` $( > <`. |
| **Subprocess & Path Confinement** | All scripts execute with `shell=False`. Every script and test target passes `safe_resolve_path(..., REPO_ROOT)` to block `../` path traversal. |
| **Secret Isolation & Redaction** | Gmail credentials (`LAB_EMAIL_*`) and `GITHUB_TOKEN` exist strictly inside GitHub Actions Secrets. `redact_secrets()` scrubs sensitive strings before writing stdout/stderr/errors to JSON or Markdown. |
| **Atomic File Persistence** | Registry, execution ledger, reports, and static exports write through `atomic_write_text` / `atomic_write_json` (temp file + `os.replace`) to avoid half-written files on interruption. |
| **SHA-256 Deduplication** | Email notifications hash `(kind, dedup_key)` into `data/history/notifications_log.json` (storing zero email addresses or PII), and Markdown/weekly reports compare content hashes before rewriting. |
| **Least-Privilege CI Tokens** | `ci.yml` requests `contents: read`; `daily-lab.yml` and `weekly-summary.yml` request only `contents: write` and `pull-requests: write`. |

---

## 6. Technology Stack & Architectural Choices

<div align="center">

### Python Engine, Verification & Visualization
![Python 3.12+](https://img.shields.io/badge/Python%203.12%2B-38BDF8?style=for-the-badge&logo=python&logoColor=090D16)
![Pytest](https://img.shields.io/badge/Pytest-FFD60A?style=for-the-badge&logo=pytest&logoColor=090D16)
![NumPy](https://img.shields.io/badge/NumPy-090D16?style=for-the-badge&logo=numpy&logoColor=38BDF8)
![Pandas](https://img.shields.io/badge/Pandas-FF3B30?style=for-the-badge&logo=pandas&logoColor=FFFFFF)
![Matplotlib](https://img.shields.io/badge/Matplotlib-FFFFFF?style=for-the-badge&logo=plotly&logoColor=FF3B30)
![Pygame](https://img.shields.io/badge/Pygame-Live%20Visualizer-15803D?style=for-the-badge&logo=python&logoColor=FFD60A)
![Ruff](https://img.shields.io/badge/Ruff-FFD60A?style=for-the-badge&logo=ruff&logoColor=090D16)
![MyPy](https://img.shields.io/badge/MyPy-38BDF8?style=for-the-badge&logo=python&logoColor=FFFFFF)
![PyYAML](https://img.shields.io/badge/PyYAML-FF3B30?style=for-the-badge&logo=yaml&logoColor=FFFFFF)

### Frontend Telemetry, Automation & Hosting
![Next.js 15](https://img.shields.io/badge/Next.js%2015-090D16?style=for-the-badge&logo=nextdotjs&logoColor=FFFFFF)
![TypeScript](https://img.shields.io/badge/TypeScript-38BDF8?style=for-the-badge&logo=typescript&logoColor=090D16)
![Tailwind CSS](https://img.shields.io/badge/Tailwind%20CSS-FFFFFF?style=for-the-badge&logo=tailwindcss&logoColor=0284C7)
![Recharts](https://img.shields.io/badge/Recharts-FFD60A?style=for-the-badge&logo=chartdotjs&logoColor=090D16)
![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-FF3B30?style=for-the-badge&logo=githubactions&logoColor=FFFFFF)
![Netlify](https://img.shields.io/badge/Netlify-38BDF8?style=for-the-badge&logo=netlify&logoColor=090D16)
![Gmail SMTP](https://img.shields.io/badge/Gmail%20SMTP-FF3B30?style=for-the-badge&logo=gmail&logoColor=FFFFFF)

</div>

| Layer | Technologies | Architectural Rationale |
| --- | --- | --- |
| **Core Runtime & Quality** | Python 3.12+, Pytest, Ruff, MyPy, PyYAML | Strict static typing on `lab/`, modern `py312` linting across all packages, fast deterministic test verification. |
| **Scientific & ML Compute** | NumPy, Pandas, `time.perf_counter_ns()`, `tracemalloc` | Real vectorized algorithms, from-scratch ML baselines, nanosecond timing, and isolated peak heap memory tracking. |
| **Charts & Animations** | Matplotlib (160-DPI PNG), Pillow, Pygame (`python -m lab animate`) | Auto-scaled static charts (linear/log detection), email CID brand marks, and interactive Pygame pipeline + speed-race visualization. |
| **Web Telemetry UI** | Next.js 15 (`output: "export"`), TypeScript, Tailwind CSS, Recharts | Zero-backend static site with lazy per-module code loading (`public/data/details/<ID>.json`) and interactive log/linear charts. |
| **CI/CD & Alerts** | GitHub Actions, GitHub REST API, Gmail SMTP SSL, Netlify | Automated daily execution, bot PR workflow, inline-image HTML alerts, and zero-config static CDN deployment (zero Cloudflare dependency). |

---

## 7. Real Comparative Benchmarks & Pygame Visualizer

All benchmarks execute explicit warmup iterations, `gc.collect()`, multiple timed iterations, and an isolated `tracemalloc` memory pass ([`lab/benchmark.py`](lab/benchmark.py)). Charts automatically switch to logarithmic scaling when the speed ratio exceeds `20x` so fast `O(log n)` implementations remain legible next to `O(n)` or `O(n²)` baselines.

### Selected Measured Results (`reports/benchmarks/`)

| Benchmark Suite | Fastest Winner | Comparison Baseline | Measured Speedup / Memory Win |
| --- | --- | --- | --- |
| `algo-search-comparison` (`n=150,000`) | **Binary Search** (`0.0191 ms`) | Linear Search (`11.3221 ms`) | **592.78x faster** |
| `algo-sorting-comparison` (`n=1,600`) | **CPython Timsort** (`0.1625 ms`) | Insertion Sort (`134.5439 ms`) | **827.96x faster** |
| `ml-classifier-latency` (`n=1,200`) | **Gaussian Naive Bayes** (`0.580 ms`, `44.7 KB`) | Vectorized k-NN (`38.879 ms`, `21,130.2 KB`) | **67.03x faster · ~472x less RAM** |
| `data-groupby-comparison` (`n=50,000`) | **Pandas `groupby().mean()`** (`4.9965 ms`) | Pure Python `dict` loop (`28.0739 ms`) | **5.62x faster** |
| `ds-queue-comparison` (`n=5,000`) | **`collections.deque` (C)** (`0.6766 ms`) | `CircularQueue` (`4.0966 ms`) | **6.05x faster** (`list.pop(0)`: `2.7167 ms`) |
| `internals-slots-memory` (`n=60,000`) | **Slotted class `__slots__`** (`9,370.6 KB`) | Regular `__dict__` class (`11,714.3 KB`) | **~20.0% lower peak heap RAM** |

| Classifier Fit + Predict Latency | Search Algorithms Comparison |
| :---: | :---: |
| ![ML Classifier Latency](reports/benchmarks/ml-classifier-latency.png) | ![Search Comparison](reports/benchmarks/algo-search-comparison.png) |

### Pygame Interactive Studio (`python -m lab animate`)

Rendered natively via **Pygame** ([`lab/visualizer_pygame.py`](lab/visualizer_pygame.py)) using real registry and benchmark telemetry — press `SPACE` in desktop mode to switch between the **5-Stage Autonomous Pipeline Flow** and the **Real Measured Benchmark Speed Race**:

<div align="center">
  <img src="docs/assets/pygame_preview.gif" alt="Pygame Autonomous Pipeline and Speed Race Preview" width="88%" />
</div>

---

## 8. 372-Module Engineering Curriculum (12 Domains)

Every domain contains **31 self-contained, documented, tested modules** (`experiments/<domain>/`), interleaved round-robin across [config/task_registry.yaml](config/task_registry.yaml):

| # | Engineering Domain | Modules | Prefix | Representative Modules |
| ---: | --- | ---: | :--- | --- |
| 1 | [Data Structures](experiments/data_structures/) | 31 | `DS-` | Circular Queue, AVL, B-Tree, Trie, Segment/Fenwick Tree, Bloom Filter, **Count-Min Sketch**, **HyperLogLog** |
| 2 | [Algorithms](experiments/algorithms/) | 31 | `AL-` | Binary/Jump Search, 3-Way Quicksort, KMP, A*, Dijkstra, Tarjan SCC, Convex Hull, **Reservoir Sampling** |
| 3 | [Python Internals](experiments/python_internals/) | 31 | `PI-` | Descriptors, Metaclasses, `__slots__` RAM, `TaskGroup`, **`memoryview` Zero-Copy**, `ExceptionGroup`, GC Stats |
| 4 | [Automation](experiments/automation/) | 31 | `AU-` | File Dedup, Log Analyzer, Cron Parser, Circuit Breaker, Webhook HMAC, Token Bucket, **DAG Runner** |
| 5 | [Data Engineering](experiments/data_engineering/) | 31 | `DE-` | Pandas ETL, SCD Type 2, Star Schema, PSI Feature Drift, Merge As-Of, **Cube Rollup**, **Orphan Audit** |
| 6 | [ML Engineering](experiments/ml_engineering/) | 31 | `ML-` | Pure-NumPy Ridge/LogReg/PCA/K-Means/DBSCAN/CART/RF, **Mahalanobis Anomaly Detector**, **Model Card Builder** |
| 7 | [Systems & Networking](experiments/systems_networking/) | 31 | `SN-` | HTTP Parser, DNS Codec, Consistent Hashing, **Write-Ahead Log**, **LSM Memtable**, **Raft Log Matching**, Prometheus |
| 8 | [Security & Cryptography](experiments/security_cryptography/) | 31 | `SC-` | Constant-Time Compare, PBKDF2, TOTP, HS256 JWT, SQL AST Audit, SSRF Guard, **ABAC**, **HMAC Artifact Signer** |
| 9 | [Numerical & Scientific](experiments/numerical_scientific/) | 31 | `NS-` | Bisection, RK4 ODE, LU/Cholesky/QR, Cooley-Tukey FFT, **SGD/Momentum/Adam**, 1D Heat PDE, **Kalman Filter** |
| 10 | [Software Architecture](experiments/software_architecture/) | 31 | `SA-` | Event Bus, Unit of Work, FSM, CQRS, Event Sourcing, Saga, **Linear NFA Regex**, **Hash-Chained Audit Log** |
| 11 | [Testing & Code Quality](experiments/testing_quality/) | 31 | `TQ-` | Property Shrinking, Mutation Testing, Pairwise, Line Coverage, **Race Detector Harness**, **Perf Budget Assert** |
| 12 | [Text, NLP & Storage](experiments/text_nlp_databases/) | 31 | `TN-` | BM25, TF-IDF, MinHash, SimHash, BWT/LZW, **Posting Compression**, **LRU Buffer Pool**, **Fuzzy Trigram Index** |

---

## 9. Live Static Dashboard ([python-engineering-lab.netlify.app](https://python-engineering-lab.netlify.app/))

Built with **Next.js 15 (`output: "export"`)**, **TypeScript**, **Tailwind CSS**, and **Recharts**. Every interactive view reads static snapshots generated by `python -m lab export`:

| Route | Purpose |
| --- | --- |
| [**Overview (`/` )**](https://python-engineering-lab.netlify.app/) | Plain-English hero guide, interactive walkthrough + speed race, KPI cards, clickable 12-domain grid, recent runs, and benchmark winners |
| [**Experiment Library (`/experiments/`)**](https://python-engineering-lab.netlify.app/experiments/) | Search & filter all 372 modules by domain/status, view Big-O complexity, limitations, and lazy-loaded Python source code |
| [**Speed Benchmarks (`/benchmarks/`)**](https://python-engineering-lab.netlify.app/benchmarks/) | Interactive Recharts Latency/Memory charts with **Auto / Log / Linear** scale switchers, winner callouts, raw tables & Matplotlib PNGs |
| [**Automation Schedule (`/automation/`)**](https://python-engineering-lab.netlify.app/automation/) | Live IST/UTC countdown to next `09:17 IST` run, priority queue preview, failed task monitor & CLI controls |
| [**Generated Reports (`/reports/`)**](https://python-engineering-lab.netlify.app/reports/) | Browse, inspect, and download Markdown Daily, Weekly, and Benchmark technical reports |
| [**Run History (`/history/`)**](https://python-engineering-lab.netlify.app/history/) | Filterable execution audit ledger with exit codes, pytest counts, durations, triggers, and redacted error details |
| [**How It Works (`/docs/`)**](https://python-engineering-lab.netlify.app/docs/) | Rendered README, System Architecture Reference, and Contributing Guidelines |
| [**Settings (`/settings/`)**](https://python-engineering-lab.netlify.app/settings/) | Non-secret notification configuration summary, schedule metadata & local display preferences |

---

## 10. Repository Layout & CLI Reference

### Directory Structure

```text
.
├── .github/workflows/       # ci.yml (PR/push CI), daily-lab.yml (09:17 IST), weekly-summary.yml (Fri 18:00 IST)
├── benchmarks/              # Comparative benchmark implementations & suite registry (runner.py, suites.py)
├── config/
│   ├── lab_config.json      # Schedule, retry backoff, timeout, SMTP & bot configuration
│   └── task_registry.yaml   # 372 validated tasks (priority, status, script, pytest command, expected schema)
├── data/
│   ├── fixtures/            # Deterministic CSV, JSON, and log inputs for automation/data modules
│   └── history/             # executions.json (audit ledger) & notifications_log.json (SHA-256 dedup log)
├── docs/
│   ├── ARCHITECTURE.md      # Deep-dive security boundaries & data-flow specification
│   └── assets/              # Gen-Z logo (svg/png), animated banner.svg, telemetry.svg & pygame_preview.gif
├── experiments/             # 12 domain packages × 31 modules = 372 documented implementations
├── lab/                     # Autonomous engine package & CLI (`python -m lab`)
├── reports/
│   ├── benchmarks/          # Measured JSON, Markdown reports, and 160-DPI Matplotlib PNG charts
│   ├── daily/               # Daily task Markdown & JSON execution reports
│   └── weekly/              # Consolidated Friday engineering digests
├── tests/                   # 544 deterministic pytest unit tests across 19 test modules (engine + 12 domains)
├── web/                     # Next.js 15 static dashboard (built to `web/out` for Netlify)
├── CONTRIBUTING.md          # Experiment authoring standards & verification checklist
├── netlify.toml             # Netlify static build settings & CSP/security headers
├── pyproject.toml           # Ruff, MyPy, Pytest, dependencies & optional `[visual]` Pygame extras
├── requirements.txt         # Runtime + test dependencies used by scheduled workflows
└── requirements-dev.txt     # Local & CI development dependencies (includes Ruff & MyPy)
```

### CLI Commands (`python -m lab`)

| Command | Description |
| --- | --- |
| `python -m lab validate` | Validates `config/task_registry.yaml` schema, unique IDs/scripts, path bounds, and `pytest` commands. |
| `python -m lab status` | Prints JSON summary of registry counts (`completed`, `pending`, `failed`) and execution history. |
| `python -m lab run-next` | Selects and runs the next eligible task (supports `--trigger`, `--dry-run`, `--force`, `--skip-benchmark`, `--notify`). |
| `python -m lab run-task <ID>` | Executes a specific experiment task ID manually and updates its status and daily report. |
| `python -m lab benchmark --id <ID>` / `--all` | Runs one or all comparative benchmark suites and exports JSON, Markdown, and PNG charts. |
| `python -m lab weekly --days 7` | Builds the rolling 7-day consolidated Markdown & JSON weekly engineering digest. |
| `python -m lab sync-readme` | Updates bounded metrics in [README.md](README.md) and regenerates [docs/assets/telemetry.svg](docs/assets/telemetry.svg). |
| `python -m lab export` | Parses module AST metadata and compiles static JSON datasets into `web/public/data/`. |
| `python -m lab animate` | Launches the **Pygame** live visualizer window (supports `--export-gif`, `--frames`, `--fps`). |
| `python -m lab notify --kind <daily\|failure\|weekly>` | Dispatches deduplicated Gmail HTML alerts if SMTP secrets are configured. |
| `python -m lab github-pr --head <branch>` | Opens or reuses an open review Pull Request under the bot identity. |

---

## 11. Local Setup, GitHub Actions, Gmail Alerts & Troubleshooting

<details>
<summary><b>Expand Full Setup, CI/CD Configuration, Gmail Secrets, Netlify Hosting & Troubleshooting Guides</b></summary>

### Local Installation & Verification

**Prerequisites:** Python `3.12+` and Node.js `22+`

```bash
# 1. Create virtual environment and install dev dependencies
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt

# Optional: enable desktop Pygame visualizer window
pip install -e ".[visual]"

# 2. Run full verification suite
python -m lab validate
ruff check lab experiments benchmarks tests
mypy lab
pytest -v

# 3. Execute engine commands & export web assets
python -m lab status
python -m lab run-next --dry-run
python -m lab benchmark --id algo-search-comparison
python -m lab sync-readme
python -m lab export

# 4. Build & preview Next.js dashboard locally
cd web && npm ci && npm run build && npm run dev
```

### GitHub Actions Automation Setup

1. Open **Repository Settings → Actions → General → Workflow permissions**:
   - Select **Read and write permissions**.
   - Check **Allow GitHub Actions to create and approve pull requests**.
2. Workflows run automatically without keeping a laptop open:
   - [`.github/workflows/daily-lab.yml`](.github/workflows/daily-lab.yml): Daily (Mon–Sun) at **09:17 IST (`47 3 * * *` UTC)**
   - [`.github/workflows/weekly-summary.yml`](.github/workflows/weekly-summary.yml): Fridays at **18:00 IST (`30 12 * * 5` UTC)**
   - [`.github/workflows/ci.yml`](.github/workflows/ci.yml): On every `push` / `pull_request` to `main`
3. Trigger manually anytime from **Actions → Daily Python Engineering Lab → Run workflow**.

### Optional Gmail Notification Secrets

Add these three repository secrets under **Settings → Secrets and variables → Actions** (never commit credentials into code or `.env` files):

| Secret Name | Value |
| --- | --- |
| `LAB_EMAIL_ADDRESS` | Sender Gmail address |
| `LAB_EMAIL_APP_PASSWORD` | 16-character Google App Password (requires 2-Step Verification) |
| `LAB_NOTIFICATION_RECIPIENT` | Destination email address for daily, failure & weekly alerts |

### Netlify Hosting Setup

Import this repository into Netlify — [netlify.toml](netlify.toml) pre-configures:
- `base = "web"`
- `command = "npm run build"`
- `publish = "out"`

No environment variables, Python runtime, Cloudflare infrastructure, or backend servers are required on Netlify.

### Troubleshooting

- **`GITHUB_TOKEN` cannot create PRs (`403`):** Enable *Allow GitHub Actions to create and approve pull requests* in repository Actions settings.
- **Same-day re-run prints `{"status": "noop"}`:** Same-day deduplication blocks running two scheduled passes for the same task ID on the same UTC day; pass `--force` only during local testing.
- **Gmail SMTP authentication error:** Standard Google account passwords fail; generate and store a 16-character Google App Password in `LAB_EMAIL_APP_PASSWORD`.
- **Dashboard missing updated modules/charts:** Run `python -m lab export` before running `npm run build` in `web/`.

</details>

---

<div align="center">

Contributions welcome under [CONTRIBUTING.md](CONTRIBUTING.md) · Licensed under [MIT](LICENSE)

</div>
