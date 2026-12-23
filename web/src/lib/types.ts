export type TaskStatus = "pending" | "in_progress" | "completed" | "failed" | "skipped";

export interface CategorySummary {
  id: string;
  label: string;
  total: number;
  completed: number;
  pending: number;
  failed: number;
}

export interface ActivityItem {
  run_id: string;
  task_id: string;
  task_title: string;
  category: string;
  category_label: string;
  status: TaskStatus;
  trigger: string;
  started_at: string;
  duration_ms: number;
  tests_passed: number;
  tests_total: number;
  report_md_path: string | null;
}

export interface BenchmarkMeasurement {
  implementation: string;
  input_size: number;
  iterations: number;
  warmup: number;
  min_ms: number;
  median_ms: number;
  mean_ms: number;
  max_ms: number;
  p95_ms: number;
  stdev_ms: number;
  peak_memory_kb: number;
  throughput_ops_sec: number;
  speedup_vs_slowest: number;
  ratio_to_fastest: number;
  notes?: string;
}

export interface BenchmarkSuite {
  id: string;
  title: string;
  category: string;
  description: string;
  executed_at: string;
  chart_filename?: string;
  chart_web_path?: string;
  markdown?: string;
  observations: string[];
  measurements: BenchmarkMeasurement[];
  environment: {
    python_version: string;
    python_implementation: string;
    platform: string;
    machine: string;
    cpu_count: number;
    numpy_version: string;
    pandas_version: string;
  };
}

export interface OverviewData {
  generated_at: string;
  metrics: {
    total_experiments: number;
    completed_experiments: number;
    pending_experiments: number;
    failed_experiments: number;
    successful_runs: number;
    failed_runs: number;
    total_runs: number;
    success_rate_pct: number;
    total_tests_passed: number;
    total_tests_failed: number;
    benchmark_suites: number;
    reports_generated: number;
  };
  categories: CategorySummary[];
  recent_activity: ActivityItem[];
  latest_benchmarks: Array<{
    id: string;
    title: string;
    category: string;
    executed_at: string;
    chart_web_path?: string;
    fastest: BenchmarkMeasurement | null;
    slowest: BenchmarkMeasurement | null;
    measurements_count: number;
  }>;
}

export interface ExperimentItem {
  id: string;
  title: string;
  category: string;
  category_label: string;
  description: string;
  module: string;
  execution_script: string;
  test_file: string;
  test_command: string;
  dependencies: string[];
  priority: number;
  status: TaskStatus;
  benchmark_id: string | null;
  last_executed_at: string | null;
  last_duration_ms: number | null;
  attempts: number;
  line_count: number;
  problem_statement: string;
  explanation: string;
  time_complexity: string;
  space_complexity: string;
  applications: string[];
  limitations: string[];
  example_input: string;
  example_output: string;
  latest_run: {
    run_id: string;
    status: TaskStatus;
    started_at: string;
    duration_ms: number;
    tests_passed: number;
    tests_failed: number;
    tests_skipped: number;
    tests_total: number;
    metrics: Record<string, unknown>;
    observations: string[];
    report_md_path: string | null;
  } | null;
  source_code?: string;
}

export interface TaskItem {
  id: string;
  title: string;
  category: string;
  description: string;
  execution_script: string;
  test_command: string;
  priority: number;
  status: TaskStatus;
  benchmark_id: string | null;
  last_executed_at: string | null;
  last_duration_ms: number | null;
  attempts: number;
  max_retries: number;
  last_error: string | null;
  last_report_path: string | null;
}

export interface ExecutionRecordItem {
  run_id: string;
  dedup_key: string;
  task_id: string;
  task_title: string;
  category: string;
  trigger: string;
  status: TaskStatus;
  started_at: string;
  finished_at: string;
  duration_ms: number;
  attempts: number;
  exit_code: number;
  tests_passed: number;
  tests_failed: number;
  tests_skipped: number;
  tests_total: number;
  error_message: string | null;
  report_md_path: string | null;
  pr_url: string | null;
  environment?: {
    python_version?: string;
    platform?: string;
  };
}

export interface HistoryData {
  generated_at: string;
  summary: {
    total_runs: number;
    successful_runs: number;
    failed_runs: number;
    skipped_runs: number;
    success_rate_pct: number;
    average_duration_ms: number;
    total_tests_passed: number;
    total_tests_failed: number;
    last_run_at: string | null;
    last_status: string | null;
  };
  items: ExecutionRecordItem[];
}

export interface ReportsData {
  generated_at: string;
  daily: Array<{
    title: string;
    task_id: string;
    category: string;
    category_label: string;
    execution_date: string;
    run_id: string;
    status: TaskStatus;
    duration_ms: number;
    tests: { passed: number; failed: number; skipped: number; total: number };
    observations: string[];
    limitations: string[];
    markdown_file: string;
    markdown: string;
  }>;
  weekly: Array<{
    week_key: string;
    generated_at: string;
    window_runs: number;
    completed_runs: number;
    failed_runs: number;
    tests_passed: number;
    tests_failed: number;
    registry_completed: number;
    registry_pending: number;
    registry_total: number;
    markdown_file: string;
    markdown: string;
  }>;
  benchmarks: Array<{
    id: string;
    title: string;
    category: string;
    executed_at: string;
    markdown_file: string;
    markdown: string;
    chart_web_path?: string;
  }>;
}

export interface DocsData {
  generated_at: string;
  sections: Array<{
    id: string;
    title: string;
    filename: string;
    content: string;
  }>;
}

export interface SettingsData {
  generated_at: string;
  project_name: string;
  version: string;
  schedule: {
    daily_cron_utc: string;
    daily_human_ist: string;
    daily_human_utc: string;
    timezone_display: string;
    utc_offset_minutes: number;
    weekly_cron_utc: string;
    weekly_human_ist: string;
    weekly_human_utc: string;
    max_tasks_per_run: number;
  };
  execution: {
    default_timeout_seconds: number;
    default_max_retries: number;
    retry_backoff_seconds: number;
    pytest_timeout_seconds: number;
    benchmark_timeout_seconds: number;
    allow_duplicate_daily_runs: boolean;
  };
  hosting: {
    frontend_platform: string;
    publish_directory: string;
    source_and_automation: string;
    runtime_backend_required: boolean;
  };
  automation_identity: {
    git_name: string;
    git_email: string;
    branch_prefix: string;
    weekly_branch_prefix: string;
    owner_review_required: boolean;
  };
  notifications: {
    provider: string;
    smtp_host: string;
    smtp_port: number;
    required_secrets: string[];
    configured_in_export_env: boolean;
    missing_secret_names: string[];
    rules: Record<string, boolean>;
  };
  github: {
    configured_in_export_env: boolean;
    repository_set: boolean;
    bot_name: string;
  };
}
