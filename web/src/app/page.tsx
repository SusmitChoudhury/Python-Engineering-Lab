import React from "react";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { getOverviewData } from "@/lib/data";
import { formatDuration, formatTimestampShort } from "@/lib/schedule";
import { MetricCard } from "@/components/MetricCard";
import { StatusBadge } from "@/components/StatusBadge";

export default function OverviewPage() {
  const data = getOverviewData();
  const { metrics, categories, recent_activity, latest_benchmarks } = data;

  return (
    <div className="space-y-8">
      {/* Page Header */}
      <header className="flex flex-col gap-3 border-b border-hairline pb-5 md:flex-row md:items-end md:justify-between">
        <div>
          <div className="font-mono text-[10.5px] uppercase tracking-[0.14em] text-olive font-semibold">
            Laboratory Overview
          </div>
          <h1 className="mt-1 text-[28px] font-semibold tracking-tight text-charcoal leading-tight">
            Engineering Status & Telemetry
          </h1>
          <p className="mt-1.5 max-w-2xl text-[13.5px] text-graphite leading-relaxed">
            Verified metrics exported directly from task executions, unit test runs, repeatable
            benchmarks, and generated Markdown reports. Zero synthetic statistics.
          </p>
        </div>
        <div className="border border-hairline bg-ivory px-3.5 py-2 text-right shrink-0">
          <div className="font-mono text-[10px] uppercase tracking-[0.1em] text-stone">
            Last Snapshot Export
          </div>
          <div className="font-mono text-[12px] text-charcoal tabular-nums">
            {formatTimestampShort(data.generated_at)}
          </div>
        </div>
      </header>

      {/* Primary KPI Grid */}
      <section className="grid grid-cols-2 gap-3.5 md:grid-cols-3 xl:grid-cols-6">
        <MetricCard
          label="Total Experiments"
          value={metrics.total_experiments}
          detail="Across 6 engineering domains"
          accent="neutral"
        />
        <MetricCard
          label="Completed"
          value={metrics.completed_experiments}
          detail={`${Math.round((metrics.completed_experiments / Math.max(1, metrics.total_experiments)) * 100)}% of registry`}
          accent="forest"
        />
        <MetricCard
          label="Pending Queue"
          value={metrics.pending_experiments}
          detail="Queued for daily runs (Mon–Sun)"
          accent="olive"
        />
        <MetricCard
          label="Successful Runs"
          value={metrics.successful_runs}
          detail={`${metrics.success_rate_pct}% run success rate`}
          accent="forest"
        />
        <MetricCard
          label="Failed Runs"
          value={metrics.failed_runs}
          detail={`${metrics.failed_experiments} registry tasks failed`}
          accent={metrics.failed_runs > 0 ? "terracotta" : "neutral"}
        />
        <MetricCard
          label="Tests Passed"
          value={metrics.total_tests_passed}
          detail={`${metrics.total_tests_failed} failed in recorded runs`}
          accent="olive"
        />
      </section>

      {/* Category Breakdown + Recent Runs */}
      <div className="grid gap-6 lg:grid-cols-12">
        {/* Category Matrix */}
        <section className="lg:col-span-5 border border-hairline bg-ivory">
          <div className="flex items-center justify-between border-b border-hairline px-5 py-3.5">
            <h2 className="text-[14px] font-semibold tracking-tight text-charcoal">
              Library Coverage by Domain
            </h2>
            <Link
              href="/experiments/"
              className="inline-flex items-center gap-1 font-mono text-[10.5px] uppercase tracking-[0.08em] text-forest hover:underline"
            >
              Browse <ArrowRight className="h-3 w-3" />
            </Link>
          </div>
          <div className="divide-y divide-hairline">
            {categories.map((cat) => {
              const pct = cat.total ? (cat.completed / cat.total) * 100 : 0;
              return (
                <div key={cat.id} className="px-5 py-3.5">
                  <div className="flex items-baseline justify-between gap-2">
                    <span className="text-[13px] font-medium text-charcoal">{cat.label}</span>
                    <span className="font-mono text-[11.5px] text-graphite tabular-nums">
                      {cat.completed}/{cat.total} completed
                    </span>
                  </div>
                  <div className="mt-2 h-1.5 w-full bg-panel overflow-hidden">
                    <div
                      className="h-full bg-forest transition-all"
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                  <div className="mt-1.5 flex items-center gap-4 font-mono text-[10.5px] text-stone tabular-nums">
                    <span>{cat.pending} pending</span>
                    {cat.failed > 0 && (
                      <span className="text-terracotta">{cat.failed} failed</span>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </section>

        {/* Recent Activity Table */}
        <section className="lg:col-span-7 border border-hairline bg-ivory flex flex-col">
          <div className="flex items-center justify-between border-b border-hairline px-5 py-3.5">
            <h2 className="text-[14px] font-semibold tracking-tight text-charcoal">
              Recent Execution Activity
            </h2>
            <Link
              href="/history/"
              className="inline-flex items-center gap-1 font-mono text-[10.5px] uppercase tracking-[0.08em] text-forest hover:underline"
            >
              Full Ledger <ArrowRight className="h-3 w-3" />
            </Link>
          </div>
          {recent_activity.length === 0 ? (
            <div className="p-8 text-[13px] text-stone">
              No execution history recorded yet. Run <code className="font-mono text-charcoal">python -m lab run-next</code>.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-hairline text-[13px]">
                <thead className="bg-panel/70">
                  <tr>
                    <th className="px-4 py-2.5 text-left font-mono text-[10px] uppercase tracking-[0.1em] text-stone font-semibold">
                      Task
                    </th>
                    <th className="px-4 py-2.5 text-left font-mono text-[10px] uppercase tracking-[0.1em] text-stone font-semibold">
                      Status
                    </th>
                    <th className="px-4 py-2.5 text-right font-mono text-[10px] uppercase tracking-[0.1em] text-stone font-semibold">
                      Tests
                    </th>
                    <th className="px-4 py-2.5 text-right font-mono text-[10px] uppercase tracking-[0.1em] text-stone font-semibold">
                      Duration
                    </th>
                    <th className="px-4 py-2.5 text-right font-mono text-[10px] uppercase tracking-[0.1em] text-stone font-semibold">
                      Executed
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-hairline">
                  {recent_activity.map((item) => (
                    <tr key={item.run_id} className="hover:bg-canvas/60">
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-2">
                          <span className="font-mono text-[11px] font-semibold text-forest">
                            {item.task_id}
                          </span>
                          <span className="text-charcoal font-medium truncate max-w-[200px]">
                            {item.task_title}
                          </span>
                        </div>
                        <div className="text-[11px] text-stone">{item.category_label}</div>
                      </td>
                      <td className="px-4 py-3">
                        <StatusBadge status={item.status} />
                      </td>
                      <td className="px-4 py-3 text-right font-mono text-[12px] text-graphite tabular-nums">
                        {item.tests_passed}/{item.tests_total}
                      </td>
                      <td className="px-4 py-3 text-right font-mono text-[12px] text-graphite tabular-nums">
                        {formatDuration(item.duration_ms)}
                      </td>
                      <td className="px-4 py-3 text-right font-mono text-[11px] text-stone tabular-nums whitespace-nowrap">
                        {formatTimestampShort(item.started_at)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>

      {/* Latest Benchmark Results */}
      <section className="space-y-3.5">
        <div className="flex items-center justify-between border-b border-hairline pb-2.5">
          <div>
            <h2 className="text-[16px] font-semibold tracking-tight text-charcoal">
              Latest Benchmark Measurements
            </h2>
            <p className="text-[12.5px] text-stone">
              Recorded wall-clock timings across {metrics.benchmark_suites} comparative suite
              {metrics.benchmark_suites === 1 ? "" : "s"} ({metrics.reports_generated} total reports generated).
            </p>
          </div>
          <Link
            href="/benchmarks/"
            className="inline-flex items-center gap-1 font-mono text-[10.5px] uppercase tracking-[0.08em] text-forest hover:underline"
          >
            Open Benchmark Centre <ArrowRight className="h-3 w-3" />
          </Link>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          {latest_benchmarks.map((b) => (
            <div key={b.id} className="border border-hairline bg-ivory flex flex-col">
              <div className="border-b border-hairline px-5 py-3.5">
                <div className="font-mono text-[10px] uppercase tracking-[0.12em] text-olive">
                  {b.id} · {b.measurements_count} data points
                </div>
                <h3 className="mt-1 text-[14px] font-semibold text-charcoal leading-snug">
                  {b.title}
                </h3>
              </div>
              {b.chart_web_path && (
                <div className="border-b border-hairline bg-[#FAF8F4] p-2">
                  <img
                    src={b.chart_web_path}
                    alt={b.title}
                    className="w-full h-auto block"
                    loading="lazy"
                  />
                </div>
              )}
              <div className="grid grid-cols-2 divide-x divide-hairline bg-panel/40 text-[12px]">
                <div className="px-4 py-3">
                  <div className="font-mono text-[9.5px] uppercase tracking-[0.1em] text-forest">
                    Fastest Measured
                  </div>
                  <div className="mt-0.5 font-medium text-charcoal truncate">
                    {b.fastest?.implementation ?? "—"}
                  </div>
                  <div className="font-mono text-[11.5px] text-graphite tabular-nums">
                    {b.fastest ? `${b.fastest.mean_ms.toFixed(4)} ms` : "—"}
                  </div>
                </div>
                <div className="px-4 py-3">
                  <div className="font-mono text-[9.5px] uppercase tracking-[0.1em] text-terracotta">
                    Slowest Measured
                  </div>
                  <div className="mt-0.5 font-medium text-charcoal truncate">
                    {b.slowest?.implementation ?? "—"}
                  </div>
                  <div className="font-mono text-[11.5px] text-graphite tabular-nums">
                    {b.slowest ? `${b.slowest.mean_ms.toFixed(4)} ms` : "—"}
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
