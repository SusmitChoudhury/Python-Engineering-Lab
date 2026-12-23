import React from "react";
import Link from "next/link";
import { ArrowRight, BarChart3, FlaskConical } from "lucide-react";
import { getOverviewData } from "@/lib/data";
import { formatDuration, formatTimestampShort } from "@/lib/schedule";
import { GitHubMark, LabLogo } from "@/components/BrandMarks";
import { LabAnimator } from "@/components/LabAnimator";
import { MetricCard } from "@/components/MetricCard";
import { StatusBadge } from "@/components/StatusBadge";

const DOMAIN_ACCENTS = [
  { border: "border-t-forest", bar: "bg-forest", badge: "bg-forest-soft text-forest" },
  { border: "border-t-sky", bar: "bg-sky", badge: "bg-sky-soft text-sky" },
  { border: "border-t-olive", bar: "bg-olive", badge: "bg-olive-soft text-olive" },
  { border: "border-t-terracotta", bar: "bg-terracotta", badge: "bg-terracotta-soft text-terracotta" },
];

export default function OverviewPage() {
  const data = getOverviewData();
  const { metrics, categories, recent_activity, latest_benchmarks } = data;

  const firstBench = latest_benchmarks[0];
  const heroRacers =
    firstBench && firstBench.fastest && firstBench.slowest
      ? [
          { name: firstBench.fastest.implementation, mean_ms: firstBench.fastest.mean_ms },
          { name: firstBench.slowest.implementation, mean_ms: firstBench.slowest.mean_ms },
        ]
      : undefined;

  return (
    <div className="space-y-9">
      {/* Section 1: Hero Welcome Banner (Easy for Anyone to Understand) */}
      <section className="rounded-2xl border border-hairline bg-ivory p-6 md:p-8 shadow-sm">
        <div className="flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-col sm:flex-row sm:items-start gap-5">
            <LabLogo className="h-20 w-20 shrink-0" />
            <div className="max-w-2xl">
              <div className="inline-flex items-center gap-2 rounded-full bg-forest-soft px-3 py-1 font-mono text-[11px] font-bold uppercase tracking-[0.08em] text-forest">
                <span className="h-2 w-2 rounded-full bg-forest animate-pulse" />
                Autonomous Daily Platform · 09:17 IST
              </div>
              <h1 className="mt-2.5 text-[28px] md:text-[34px] font-bold tracking-tight text-charcoal leading-tight">
                Python Engineering Lab
              </h1>
              <p className="mt-2 text-[15px] text-graphite leading-relaxed">
                Every morning at <strong>9:17 AM IST</strong>, our automated runner tests a real
                Python engineering module, checks accuracy with <code className="font-mono">pytest</code>,
                benchmarks speed &amp; memory, opens a GitHub Pull Request, and emails a report —{" "}
                <strong>zero manual work required</strong>.
              </p>
              <div className="mt-4 flex flex-wrap gap-3">
                <Link
                  href="/experiments/"
                  className="inline-flex items-center gap-2 rounded-lg bg-forest px-4 py-2.5 text-[14px] font-semibold text-white hover:opacity-95 shadow-sm"
                >
                  <FlaskConical className="h-4 w-4" />
                  Browse {metrics.total_experiments} Experiments
                </Link>
                <Link
                  href="/benchmarks/"
                  className="inline-flex items-center gap-2 rounded-lg bg-sky px-4 py-2.5 text-[14px] font-semibold text-white hover:opacity-95 shadow-sm"
                >
                  <BarChart3 className="h-4 w-4" />
                  Explore Benchmarks
                </Link>
                <a
                  href="https://github.com/SusmitChoudhury/Python-Engineering-Lab"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2 rounded-lg border border-hairline-strong bg-canvas px-4 py-2.5 text-[14px] font-semibold text-charcoal hover:bg-panel"
                >
                  <GitHubMark className="h-4 w-4" />
                  GitHub Repository
                </a>
              </div>
            </div>
          </div>

          <div className="rounded-xl border border-hairline bg-canvas px-5 py-4 lg:text-right shrink-0">
            <div className="font-mono text-[11px] font-bold uppercase tracking-[0.1em] text-stone">
              Last Synced Snapshot
            </div>
            <div className="mt-1 font-mono text-[14px] font-bold text-charcoal tabular-nums">
              {formatTimestampShort(data.generated_at)}
            </div>
            <div className="mt-1 text-[12.5px] font-medium text-forest">
              {metrics.success_rate_pct}% Automated Reliability
            </div>
          </div>
        </div>
      </section>

      {/* Section 2: Interactive Animation Showcase */}
      <LabAnimator
        totalExperiments={metrics.total_experiments}
        completedExperiments={metrics.completed_experiments}
        benchTitle={firstBench?.title}
        racers={heroRacers}
      />

      {/* Section 3: Key Metrics at a Glance */}
      <section className="space-y-3">
        <div>
          <h2 className="text-[19px] font-bold tracking-tight text-charcoal">
            Key Progress at a Glance
          </h2>
          <p className="text-[13.5px] text-graphite">
            Verified numbers exported directly from real test runs — nothing hardcoded.
          </p>
        </div>
        <div className="grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-6">
          <MetricCard
            label="Total Modules"
            value={metrics.total_experiments}
            detail={`Across ${categories.length} engineering fields`}
            accent="sky"
          />
          <MetricCard
            label="Completed"
            value={metrics.completed_experiments}
            detail={`${Math.round((metrics.completed_experiments / Math.max(1, metrics.total_experiments)) * 100)}% of 1-year queue`}
            accent="forest"
          />
          <MetricCard
            label="Queued Next"
            value={metrics.pending_experiments}
            detail="Scheduled 1 per day (Mon–Sun)"
            accent="olive"
          />
          <MetricCard
            label="Successful Runs"
            value={metrics.successful_runs}
            detail={`${metrics.success_rate_pct}% pass rate`}
            accent="forest"
          />
          <MetricCard
            label="Failed Runs"
            value={metrics.failed_runs}
            detail={`${metrics.failed_experiments} tasks need attention`}
            accent={metrics.failed_runs > 0 ? "terracotta" : "neutral"}
          />
          <MetricCard
            label="Tests Passed"
            value={metrics.total_tests_passed}
            detail={`${metrics.total_tests_failed} failed in history`}
            accent="sky"
          />
        </div>
      </section>

      {/* Section 4: 12 Engineering Domains */}
      <section className="space-y-3.5">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-[19px] font-bold tracking-tight text-charcoal">
              {categories.length} Engineering Domains
            </h2>
            <p className="text-[13.5px] text-graphite">
              Click any subject below to inspect its working Python source code and unit tests.
            </p>
          </div>
          <Link
            href="/experiments/"
            className="inline-flex items-center gap-1.5 font-mono text-[12px] font-bold uppercase tracking-[0.06em] text-sky hover:underline"
          >
            View All <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
        <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {categories.map((cat, idx) => {
            const pct = cat.total ? (cat.completed / cat.total) * 100 : 0;
            const style = DOMAIN_ACCENTS[idx % DOMAIN_ACCENTS.length];
            return (
              <Link
                key={cat.id}
                href={`/experiments/?category=${cat.id}`}
                className={`group rounded-xl border border-hairline border-t-4 ${style.border} bg-ivory p-4 shadow-sm hover:shadow-md transition-all`}
              >
                <div className="flex items-start justify-between gap-2">
                  <span className="text-[15px] font-bold text-charcoal group-hover:text-sky transition-colors">
                    {cat.label}
                  </span>
                  <span
                    className={`rounded-full px-2 py-0.5 font-mono text-[11px] font-bold tabular-nums shrink-0 ${style.badge}`}
                  >
                    {cat.completed}/{cat.total}
                  </span>
                </div>
                <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-panel">
                  <div
                    className={`h-full rounded-full transition-all ${style.bar}`}
                    style={{ width: `${Math.max(cat.completed > 0 ? 5 : 0, pct)}%` }}
                  />
                </div>
                <div className="mt-2.5 flex items-center justify-between font-mono text-[11.5px] text-stone tabular-nums">
                  <span>{cat.pending} queued</span>
                  <span>{Math.round(pct)}% done</span>
                </div>
              </Link>
            );
          })}
        </div>
      </section>

      {/* Section 5: Recent Execution Activity */}
      <section className="rounded-xl border border-hairline bg-ivory shadow-sm overflow-hidden">
        <div className="flex items-center justify-between border-b border-hairline px-5 py-4">
          <div>
            <h2 className="text-[17px] font-bold tracking-tight text-charcoal">
              Latest Automated Executions
            </h2>
            <p className="text-[13px] text-stone">
              Recent Python experiments verified automatically by GitHub Actions.
            </p>
          </div>
          <Link
            href="/history/"
            className="inline-flex items-center gap-1.5 font-mono text-[12px] font-bold uppercase tracking-[0.06em] text-forest hover:underline"
          >
            Full Ledger <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
        {recent_activity.length === 0 ? (
          <div className="p-8 text-[14px] text-stone">
            No execution history recorded yet. Run{" "}
            <code className="font-mono text-charcoal">python -m lab run-next</code>.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-hairline text-[13.5px]">
              <thead className="bg-panel/70">
                <tr>
                  <th className="px-4 py-3 text-left font-mono text-[11px] font-bold uppercase tracking-[0.08em] text-stone">
                    Experiment
                  </th>
                  <th className="px-4 py-3 text-left font-mono text-[11px] font-bold uppercase tracking-[0.08em] text-stone">
                    Domain
                  </th>
                  <th className="px-4 py-3 text-left font-mono text-[11px] font-bold uppercase tracking-[0.08em] text-stone">
                    Status
                  </th>
                  <th className="px-4 py-3 text-right font-mono text-[11px] font-bold uppercase tracking-[0.08em] text-stone">
                    Tests
                  </th>
                  <th className="px-4 py-3 text-right font-mono text-[11px] font-bold uppercase tracking-[0.08em] text-stone">
                    Duration
                  </th>
                  <th className="px-4 py-3 text-right font-mono text-[11px] font-bold uppercase tracking-[0.08em] text-stone">
                    Executed
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-hairline">
                {recent_activity.map((item) => (
                  <tr key={item.run_id} className="hover:bg-canvas/70">
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2.5 min-w-0">
                        <span className="rounded bg-forest-soft px-2 py-0.5 font-mono text-[11.5px] font-bold text-forest whitespace-nowrap shrink-0">
                          {item.task_id}
                        </span>
                        <span className="text-charcoal font-semibold truncate max-w-[260px]">
                          {item.task_title}
                        </span>
                      </div>
                    </td>
                    <td className="px-4 py-3 text-[13px] text-graphite whitespace-nowrap">
                      {item.category_label}
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap">
                      <StatusBadge status={item.status} />
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-[13px] font-semibold text-charcoal tabular-nums whitespace-nowrap">
                      {item.tests_passed}/{item.tests_total}
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-[13px] text-graphite tabular-nums whitespace-nowrap">
                      {formatDuration(item.duration_ms)}
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-[12px] text-stone tabular-nums whitespace-nowrap">
                      {formatTimestampShort(item.started_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Section 6: Latest Benchmark Results */}
      <section className="space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-[19px] font-bold tracking-tight text-charcoal">
              Latest Speed &amp; Memory Comparisons
            </h2>
            <p className="text-[13.5px] text-graphite">
              Visual proof showing which implementation runs fastest across {metrics.benchmark_suites} benchmark suites.
            </p>
          </div>
          <Link
            href="/benchmarks/"
            className="inline-flex items-center gap-1.5 font-mono text-[12px] font-bold uppercase tracking-[0.06em] text-sky hover:underline"
          >
            Interactive Charts <ArrowRight className="h-4 w-4" />
          </Link>
        </div>

        <div className="grid gap-5 md:grid-cols-2">
          {latest_benchmarks.map((b) => (
            <div key={b.id} className="rounded-xl border border-hairline bg-ivory shadow-sm overflow-hidden flex flex-col">
              <div className="border-b border-hairline px-5 py-4">
                <div className="font-mono text-[11px] font-bold uppercase tracking-[0.1em] text-sky">
                  {b.id} · {b.measurements_count} real measurements
                </div>
                <h3 className="mt-1 text-[16px] font-bold text-charcoal leading-snug">
                  {b.title}
                </h3>
              </div>
              {b.chart_web_path && (
                <div className="border-b border-hairline bg-[#FCFAF5] p-3">
                  <img
                    src={b.chart_web_path}
                    alt={b.title}
                    className="w-full h-auto block rounded-lg"
                    loading="lazy"
                  />
                </div>
              )}
              <div className="grid grid-cols-2 divide-x divide-hairline bg-panel/50 text-[13px]">
                <div className="px-4 py-3.5">
                  <div className="font-mono text-[10.5px] font-bold uppercase tracking-[0.08em] text-forest">
                    Fastest Winner
                  </div>
                  <div className="mt-0.5 font-bold text-charcoal truncate">
                    {b.fastest?.implementation ?? "—"}
                  </div>
                  <div className="font-mono text-[12.5px] font-semibold text-forest tabular-nums">
                    {b.fastest ? `${b.fastest.mean_ms.toFixed(4)} ms` : "—"}
                  </div>
                </div>
                <div className="px-4 py-3.5">
                  <div className="font-mono text-[10.5px] font-bold uppercase tracking-[0.08em] text-terracotta">
                    Baseline / Slowest
                  </div>
                  <div className="mt-0.5 font-bold text-charcoal truncate">
                    {b.slowest?.implementation ?? "—"}
                  </div>
                  <div className="font-mono text-[12.5px] font-semibold text-terracotta tabular-nums">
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
