"use client";

import React, { useEffect, useState } from "react";
import type { ExecutionRecordItem, SettingsData, TaskItem } from "@/lib/types";
import { formatDuration, formatTimestampShort, getNextScheduledRun } from "@/lib/schedule";
import { MetricCard } from "./MetricCard";
import { StatusBadge } from "./StatusBadge";
import { CodeBlock } from "./CodeBlock";

export function AutomationView({
  tasks,
  history,
  settings,
}: {
  tasks: TaskItem[];
  history: ExecutionRecordItem[];
  settings: SettingsData;
}) {
  const [nextRun, setNextRun] = useState<ReturnType<typeof getNextScheduledRun> | null>(null);

  useEffect(() => {
    setNextRun(getNextScheduledRun(new Date()));
    const timer = window.setInterval(() => setNextRun(getNextScheduledRun(new Date())), 60000);
    return () => window.clearInterval(timer);
  }, []);

  const failedTasks = tasks.filter((t) => t.status === "failed");
  const pendingTasks = tasks
    .filter((t) => t.status === "pending")
    .sort((a, b) => a.priority - b.priority || a.id.localeCompare(b.id));
  const lastRun = history[0] ?? null;

  return (
    <div className="space-y-7">
      <header className="border-b border-hairline pb-5">
        <div className="font-mono text-[10.5px] uppercase tracking-[0.14em] text-olive font-semibold">
          Automation Centre
        </div>
        <h1 className="mt-1 text-[28px] font-semibold tracking-tight text-charcoal">
          Scheduled Execution & Task Queue
        </h1>
        <p className="mt-1.5 max-w-2xl text-[13.5px] text-graphite">
          Autonomous daily execution (Monday–Sunday) runs inside GitHub Actions with no persistent server or
          Antigravity dependency. Bot pull requests await owner review before merging to{" "}
          <code className="font-mono text-charcoal">main</code>.
        </p>
      </header>

      {/* Status Cards */}
      <section className="grid gap-3.5 sm:grid-cols-2 lg:grid-cols-4">
        <MetricCard
          label="Workflow Schedule"
          value="09:17 IST"
          detail={`Daily (Mon–Sun) · cron ${settings.schedule.daily_cron_utc} UTC`}
          accent="forest"
        />
        <MetricCard
          label="Next Scheduled Run"
          value={nextRun ? nextRun.relativeLabel : "Daily"}
          detail={nextRun ? `${nextRun.istLabel} (${nextRun.utcLabel})` : "03:47 UTC"}
          accent="olive"
        />
        <MetricCard
          label="Last Recorded Run"
          value={lastRun ? lastRun.task_id : "None"}
          detail={
            lastRun
              ? `${lastRun.status.toUpperCase()} · ${formatTimestampShort(lastRun.started_at)}`
              : "No runs recorded"
          }
          accent={lastRun?.status === "failed" ? "terracotta" : "forest"}
        />
        <MetricCard
          label="Failed Queue Tasks"
          value={failedTasks.length}
          detail={`${pendingTasks.length} pending tasks ready`}
          accent={failedTasks.length > 0 ? "terracotta" : "neutral"}
        />
      </section>

      {/* Failed Tasks Alert Panel */}
      <section className="border border-hairline bg-ivory">
        <div className="border-b border-hairline px-5 py-3.5 flex items-center justify-between">
          <h2 className="text-[14px] font-semibold text-charcoal">Failed Tasks Requiring Attention</h2>
          <span className="font-mono text-[11px] text-stone tabular-nums">
            {failedTasks.length} active
          </span>
        </div>
        {failedTasks.length === 0 ? (
          <div className="px-5 py-4 text-[13px] text-forest bg-forest-soft/45">
            All executed registry tasks passed validation and unit tests with zero active failures.
          </div>
        ) : (
          <div className="divide-y divide-hairline">
            {failedTasks.map((t) => (
              <div key={t.id} className="px-5 py-3.5">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[12px] font-semibold text-terracotta">
                    {t.id} — {t.title}
                  </span>
                  <span className="font-mono text-[11px] text-stone">
                    Attempts: {t.attempts}/{t.max_retries + 1}
                  </span>
                </div>
                <p className="mt-1 font-mono text-[12px] text-graphite">{t.last_error}</p>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Pending Priority Queue */}
      <section className="border border-hairline bg-ivory">
        <div className="border-b border-hairline px-5 py-3.5 flex items-center justify-between">
          <h2 className="text-[14px] font-semibold text-charcoal">
            Upcoming Eligible Task Queue (next 12 of {pendingTasks.length})
          </h2>
          <span className="font-mono text-[10.5px] uppercase tracking-[0.08em] text-stone">
            1 task / scheduled run
          </span>
        </div>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-hairline text-[13px]">
            <thead className="bg-panel/70">
              <tr>
                <th className="px-4 py-2.5 text-left font-mono text-[10px] uppercase tracking-[0.1em] text-stone">
                  Priority
                </th>
                <th className="px-4 py-2.5 text-left font-mono text-[10px] uppercase tracking-[0.1em] text-stone">
                  ID
                </th>
                <th className="px-4 py-2.5 text-left font-mono text-[10px] uppercase tracking-[0.1em] text-stone">
                  Title
                </th>
                <th className="px-4 py-2.5 text-left font-mono text-[10px] uppercase tracking-[0.1em] text-stone">
                  Benchmark
                </th>
                <th className="px-4 py-2.5 text-left font-mono text-[10px] uppercase tracking-[0.1em] text-stone">
                  Status
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-hairline">
              {pendingTasks.slice(0, 12).map((task) => (
                <tr key={task.id} className="hover:bg-canvas/60">
                  <td className="px-4 py-2.5 font-mono text-[12px] text-stone tabular-nums">
                    P{task.priority}
                  </td>
                  <td className="px-4 py-2.5 font-mono text-[12px] font-semibold text-forest">
                    {task.id}
                  </td>
                  <td className="px-4 py-2.5 text-charcoal font-medium">{task.title}</td>
                  <td className="px-4 py-2.5 font-mono text-[11px] text-graphite">
                    {task.benchmark_id ?? "—"}
                  </td>
                  <td className="px-4 py-2.5">
                    <StatusBadge status={task.status} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Recent Runs + Manual Instructions */}
      <div className="grid gap-6 lg:grid-cols-2">
        <section className="border border-hairline bg-ivory">
          <div className="border-b border-hairline px-5 py-3.5">
            <h2 className="text-[14px] font-semibold text-charcoal">Execution Identity & Policies</h2>
          </div>
          <dl className="divide-y divide-hairline text-[13px]">
            <div className="flex justify-between px-5 py-3 gap-4">
              <dt className="text-stone">Automation Bot Identity</dt>
              <dd className="font-mono text-charcoal">{settings.automation_identity.git_name}</dd>
            </div>
            <div className="flex justify-between px-5 py-3 gap-4">
              <dt className="text-stone">Daily Branch Prefix</dt>
              <dd className="font-mono text-charcoal">{settings.automation_identity.branch_prefix}</dd>
            </div>
            <div className="flex justify-between px-5 py-3 gap-4">
              <dt className="text-stone">Weekly Summary Cron (UTC)</dt>
              <dd className="font-mono text-charcoal">
                {settings.schedule.weekly_cron_utc} ({settings.schedule.weekly_human_ist})
              </dd>
            </div>
            <div className="flex justify-between px-5 py-3 gap-4">
              <dt className="text-stone">Default Timeout / Retries</dt>
              <dd className="font-mono text-charcoal tabular-nums">
                {settings.execution.default_timeout_seconds}s / {settings.execution.default_max_retries} retries
              </dd>
            </div>
            <div className="flex justify-between px-5 py-3 gap-4">
              <dt className="text-stone">Latest Duration</dt>
              <dd className="font-mono text-charcoal tabular-nums">
                {lastRun ? formatDuration(lastRun.duration_ms) : "—"}
              </dd>
            </div>
          </dl>
        </section>

        <section className="border border-hairline bg-ivory p-5 space-y-3">
          <h2 className="text-[14px] font-semibold text-charcoal">Manual Execution Instructions</h2>
          <p className="text-[13px] text-graphite leading-relaxed">
            Trigger runs either via GitHub Actions (<code className="font-mono">workflow_dispatch</code>)
            or locally from the repository root. The static dashboard never executes commands directly.
          </p>
          <CodeBlock
            filename="manual-run.sh"
            maxHeight="210px"
            code={`# 1. Validate task registry and safety rules
python -m lab validate

# 2. Preview next eligible task without executing
python -m lab run-next --dry-run

# 3. Execute next eligible task, verify pytest, benchmark & report
python -m lab run-next --trigger manual

# 4. Sync README table and regenerate static dashboard JSON
python -m lab sync-readme && python -m lab export`}
          />
        </section>
      </div>
    </div>
  );
}
