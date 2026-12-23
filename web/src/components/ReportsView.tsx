"use client";

import React, { useMemo, useState } from "react";
import { Download } from "lucide-react";
import type { ReportsData } from "@/lib/types";
import { formatDuration, formatTimestampShort } from "@/lib/schedule";
import { MarkdownView } from "./MarkdownView";
import { StatusBadge } from "./StatusBadge";

type ReportTab = "daily" | "weekly" | "benchmarks";

interface NormalizedEntry {
  key: string;
  title: string;
  subtitle: string;
  filename: string;
  markdown: string;
  status?: string;
}

export function ReportsView({ data }: { data: ReportsData }) {
  const [tab, setTab] = useState<ReportTab>("daily");
  const [selectedKey, setSelectedKey] = useState<string>("");

  const entries = useMemo<NormalizedEntry[]>(() => {
    if (tab === "daily") {
      return data.daily.map((r) => ({
        key: r.run_id,
        title: `${r.task_id} — ${r.title}`,
        subtitle: `${formatTimestampShort(r.execution_date)} · ${formatDuration(r.duration_ms)}`,
        filename: r.markdown_file,
        markdown: r.markdown,
        status: r.status,
      }));
    }
    if (tab === "weekly") {
      return data.weekly.map((w) => ({
        key: w.week_key,
        title: `Weekly Summary — ${w.week_key}`,
        subtitle: `${w.completed_runs} completed · ${w.tests_passed} tests passed`,
        filename: w.markdown_file,
        markdown: w.markdown,
      }));
    }
    return data.benchmarks.map((b) => ({
      key: b.id,
      title: b.title,
      subtitle: `${b.category.replace("_", " ")} · ${formatTimestampShort(b.executed_at)}`,
      filename: b.markdown_file,
      markdown: b.markdown,
    }));
  }, [tab, data]);

  const active = entries.find((e) => e.key === selectedKey) ?? entries[0] ?? null;

  const handleDownload = (entry: NormalizedEntry) => {
    const blob = new Blob([entry.markdown], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = entry.filename || "report.md";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <header className="border-b border-hairline pb-5">
        <div className="font-mono text-[10.5px] uppercase tracking-[0.14em] text-olive font-semibold">
          Technical Reports
        </div>
        <h1 className="mt-1 text-[28px] font-semibold tracking-tight text-charcoal">
          Generated Daily, Weekly & Benchmark Reports
        </h1>
        <p className="mt-1.5 max-w-2xl text-[13.5px] text-graphite">
          Every Markdown report is persisted alongside its structured JSON payload and deduplicated
          via SHA-256 content hashes. Download any report directly from your browser.
        </p>
      </header>

      {/* Tabs */}
      <div className="flex border-b border-hairline gap-6">
        {(
          [
            ["daily", `Daily Reports (${data.daily.length})`],
            ["weekly", `Weekly Summaries (${data.weekly.length})`],
            ["benchmarks", `Benchmark Reports (${data.benchmarks.length})`],
          ] as const
        ).map(([id, label]) => (
          <button
            key={id}
            type="button"
            onClick={() => {
              setTab(id);
              setSelectedKey("");
            }}
            className={`pb-2.5 text-[13px] font-medium border-b-2 transition-colors ${
              tab === id
                ? "border-forest text-charcoal"
                : "border-transparent text-stone hover:text-charcoal"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {/* Viewer Split */}
      <div className="grid gap-5 lg:grid-cols-12 items-start">
        <div className="lg:col-span-4 border border-hairline bg-ivory divide-y divide-hairline max-h-[760px] overflow-y-auto">
          {entries.length === 0 ? (
            <div className="p-6 text-[13px] text-stone">No reports in this category yet.</div>
          ) : (
            entries.map((entry) => {
              const selected = active?.key === entry.key;
              return (
                <button
                  key={entry.key}
                  type="button"
                  onClick={() => setSelectedKey(entry.key)}
                  className={`w-full text-left px-4 py-3.5 border-l-2 transition-colors ${
                    selected
                      ? "border-forest bg-panel/75"
                      : "border-transparent hover:bg-canvas/70"
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <span className="text-[13px] font-medium text-charcoal leading-snug">
                      {entry.title}
                    </span>
                    {entry.status && <StatusBadge status={entry.status} />}
                  </div>
                  <div className="mt-1 font-mono text-[11px] text-stone">{entry.subtitle}</div>
                </button>
              );
            })
          )}
        </div>

        <div className="lg:col-span-8 border border-hairline bg-ivory">
          {active ? (
            <>
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-hairline bg-panel/50 px-6 py-3">
                <span className="font-mono text-[11.5px] text-graphite">{active.filename}</span>
                <button
                  type="button"
                  onClick={() => handleDownload(active)}
                  className="inline-flex items-center gap-1.5 border border-forest bg-forest px-3 py-1.5 font-mono text-[10.5px] uppercase tracking-[0.06em] text-ivory hover:bg-forest/90"
                >
                  <Download className="h-3.5 w-3.5" />
                  Download Markdown
                </button>
              </div>
              <div className="px-6 py-5">
                <MarkdownView content={active.markdown} />
              </div>
            </>
          ) : (
            <div className="p-8 text-[13px] text-stone">Select a report to inspect its contents.</div>
          )}
        </div>
      </div>
    </div>
  );
}
