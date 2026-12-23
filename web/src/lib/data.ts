import fs from "node:fs";
import path from "node:path";
import type {
  BenchmarkSuite,
  DocsData,
  ExperimentItem,
  HistoryData,
  OverviewData,
  ReportsData,
  SettingsData,
  TaskItem,
} from "./types";

const DATA_DIR = path.join(process.cwd(), "public", "data");

function readJsonFile<T>(filename: string): T {
  const fullPath = path.join(DATA_DIR, filename);
  const raw = fs.readFileSync(fullPath, "utf-8");
  return JSON.parse(raw) as T;
}

export function getOverviewData(): OverviewData {
  return readJsonFile<OverviewData>("overview.json");
}

export function getExperimentsData(): { generated_at: string; items: ExperimentItem[] } {
  return readJsonFile<{ generated_at: string; items: ExperimentItem[] }>("experiments.json");
}

export function getTasksData(): { generated_at: string; items: TaskItem[] } {
  return readJsonFile<{ generated_at: string; items: TaskItem[] }>("tasks.json");
}

export function getBenchmarksData(): { generated_at: string; items: BenchmarkSuite[] } {
  return readJsonFile<{ generated_at: string; items: BenchmarkSuite[] }>("benchmarks.json");
}

export function getReportsData(): ReportsData {
  return readJsonFile<ReportsData>("reports.json");
}

export function getHistoryData(): HistoryData {
  return readJsonFile<HistoryData>("history.json");
}

export function getDocsData(): DocsData {
  return readJsonFile<DocsData>("docs.json");
}

export function getSettingsData(): SettingsData {
  return readJsonFile<SettingsData>("settings.json");
}
