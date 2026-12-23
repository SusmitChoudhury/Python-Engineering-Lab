"use client";

import React, { useMemo, useState } from "react";
import type { HistoryData } from "@/lib/types";
import { formatDuration, formatTimestampShort } from "@/lib/schedule";
import { MetricCard } from "./MetricCard";
import { StatusBadge } from "./StatusBadge";

export function HistoryView({ data }: { data: HistoryData }) {
  const [statusFilter, setStatusFilter] = useState("all");
  const [expandedId, setExpandedId] = useState<string | null>(data.items[0]?.run_id ?? null);

  const filtered = useMemo(() => {
    return data.items.filter((item) => statusFilter === "all" || item.status === statusFilter);
  }, [data.items, statusFilter]);

  return (
    <div className="space-y-7">
      <header className="border-b border-hairline pb-5">
        <div className="font-mono text-[10.5px] uppercase tracking-[0.14em] text-olive font-semibold">
          Execution History
        </div>
        <h1 className="mt-1 text-[28px] font-semibold tracking-tight text-charcoal">
          Immutable Run Audit Ledger
        </h1>
        <p className="mt-1.5 max-w-2xl text-[13.5px] text-graphite">
          Complete history of recorded task executions including exit codes, retry counts, unit test
          outcomes, runtime environment, and linked report paths.
        </p>
      </header>

      <section className="grid grid-cols-2 gap-3.5 lg:grid-cols-4">
        <MetricCard label="Total Runs" value={data.summary.total_runs} accent="neutral" />
        <MetricCard
          label="Success Rate"
          value={`${data.summary.success_rate_pct}%`}
          detail={`${data.summary.successful_runs} passed · ${data.summary.failed_runs} failed`}
          accent="forest"
        />
        <MetricCard
          label="Avg Run Duration"
          value={formatDuration(data.summary.average_duration_ms)}
          accent="olive"
        />
        <MetricCard
          label="Cumulative Tests"
          value={data.summary.total_tests_passed}
          detail={`${data.summary.total_tests_failed} failures recorded`}
          accent="neutral"
        />
      </section>

      {/* Filter Bar */}
      <div className="flex flex-wrap items-center gap-2">
        {(["all", "completed", "failed", "skipped"] as const).map((status) => (
          <button
            key={status}
            type="button"
            onClick={() => setStatusFilter(status)}
            className={`border px-3 py-1.5 font-mono text-[10.5px] uppercase tracking-[0.08em] ${
              statusFilter === status
                ? "border-forest bg-forest text-ivory"
                : "border-hairline bg-ivory text-graphite hover:border-hairline-strong"
            }`}
          >
            {status}
          </button>
        ))}
        <span className="ml-auto font-mono text-[11px] text-stone tabular-nums">
          {filtered.length} record{filtered.length === 1 ? "" : "s"}
        </span>
      </div>

      {/* Ledger Table */}
      <section className="border border-hairline bg-ivory divide-y divide-hairline">
        {filtered.length === 0 ? (
          <div className="p-8 text-[13px] text-stone">
            No execution records match the selected status filter.
          </div>
        ) : (
          filtered.map((rec) => {
            const expanded = expandedId === rec.run_id;
            return (
              <div key={rec.run_id}>
                <button
                  type="button"
                  onClick={() => setExpandedId(expanded ? null : rec.run_id)}
                  className="w-full px-5 py-3.5 text-left hover:bg-canvas/70 transition-colors"
                >
                  <div className="grid grid-cols-1 gap-2 md:grid-cols-12 md:items-center">
                    <div className="md:col-span-4 flex items-center gap-2.5 min-w-0">
                      <span className="font-mono text-[11.5px] font-semibold text-forest shrink-0">
                        {rec.task_id}
                      </span>
                      <span className="text-[13.5px] font-medium text-charcoal truncate">
                        {rec.task_title}
                      </span>
                    </div>
                    <div className="md:col-span-2">
                      <StatusBadge status={rec.status} />
                    </div>
                    <div className="md:col-span-2 font-mono text-[11.5px] text-graphite tabular-nums">
                      {rec.tests_passed}/{rec.tests_total} tests
                    </div>
                    <div className="md:col-span-1 font-mono text-[11.5px] text-graphite tabular-nums">
                      {formatDuration(rec.duration_ms)}
                    </div>
                    <div className="md:col-span-3 md:text-right font-mono text-[11px] text-stone tabular-nums">
                      {formatTimestampShort(rec.started_at)}
                    </div>
                  </div>
                </button>

                {expanded && (
                  <div className="border-t border-hairline bg-panel/45 px-5 py-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4 text-[12px]">
                    <div>
                      <div className="font-mono text-[9.5px] uppercase tracking-[0.1em] text-stone">
                        Run ID
                      </div>
                      <div className="mt-0.5 font-mono text-charcoal break-all">{rec.run_id}</div>
                    </div>
                    <div>
                      <div className="font-mono text-[9.5px] uppercase tracking-[0.1em] text-stone">
                        Dedup Key / Trigger
                      </div>
                      <div className="mt-0.5 font-mono text-charcoal">
                        {rec.dedup_key} ({rec.trigger})
                      </div>
                    </div>
                    <div>
                      <div className="font-mono text-[9.5px] uppercase tracking-[0.1em] text-stone">
                        Exit Code / Attempts
                      </div>
                      <div className="mt-0.5 font-mono text-charcoal tabular-nums">
                        exit {rec.exit_code} · {rec.attempts} attempt{rec.attempts === 1 ? "" : "s"}
                      </div>
                    </div>
                    <div>
                      <div className="font-mono text-[9.5px] uppercase tracking-[0.1em] text-stone">
                        Environment
                      </div>
                      <div className="mt-0.5 font-mono text-charcoal">
                        Python {rec.environment?.python_version ?? "—"}
                      </div>
                    </div>
                    {rec.report_md_path && (
                      <div className="sm:col-span-2">
                        <div className="font-mono text-[9.5px] uppercase tracking-[0.1em] text-stone">
                          Generated Report
                        </div>
                        <div className="mt-0.5 font-mono text-forest">{rec.report_md_path}</div>
                      </div>
                    )}
                    {rec.error_message && (
                      <div className="sm:col-span-2 lg:col-span-4 border border-terracotta/40 bg-terracotta-soft p-3 font-mono text-[11.5px] text-terracotta">
                        {rec.error_message}
                      </div>
                    )}
                  </div>
                )}
              </div>
            );
          })
        )}
      </section>
    </div>
  );
}
