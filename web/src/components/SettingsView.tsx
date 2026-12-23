"use client";

import React, { useEffect, useState } from "react";
import type { SettingsData } from "@/lib/types";
import { formatTimestampShort } from "@/lib/schedule";

const PREFS_KEY = "python_lab_ui_prefs_v1";

interface UiPrefs {
  defaultMetric: "mean_ms" | "peak_memory_kb";
  timezone: "IST" | "UTC";
  compactTables: boolean;
}

const DEFAULT_PREFS: UiPrefs = {
  defaultMetric: "mean_ms",
  timezone: "IST",
  compactTables: false,
};

export function SettingsView({ settings }: { settings: SettingsData }) {
  const [prefs, setPrefs] = useState<UiPrefs>(DEFAULT_PREFS);
  const [savedNote, setSavedNote] = useState(false);

  useEffect(() => {
    try {
      const raw = window.localStorage.getItem(PREFS_KEY);
      if (raw) {
        setPrefs({ ...DEFAULT_PREFS, ...(JSON.parse(raw) as Partial<UiPrefs>) });
      }
    } catch {
      // Ignore unavailable localStorage
    }
  }, []);

  const updatePref = <K extends keyof UiPrefs>(key: K, val: UiPrefs[K]) => {
    const next = { ...prefs, [key]: val };
    setPrefs(next);
    try {
      window.localStorage.setItem(PREFS_KEY, JSON.stringify(next));
      setSavedNote(true);
      window.setTimeout(() => setSavedNote(false), 1500);
    } catch {
      // Ignore write failures
    }
  };

  return (
    <div className="space-y-7">
      <header className="border-b border-hairline pb-5">
        <div className="font-mono text-[10.5px] uppercase tracking-[0.14em] text-olive font-semibold">
          Configuration & Preferences
        </div>
        <h1 className="mt-1 text-[28px] font-semibold tracking-tight text-charcoal">
          Lab Settings & Integration Status
        </h1>
        <p className="mt-1.5 max-w-2xl text-[13.5px] text-graphite">
          Secrets are stored strictly in GitHub Actions and never exposed to the browser or static
          bundle. This page displays non-secret status metadata only.
        </p>
      </header>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Email Notification Status */}
        <section className="border border-hairline bg-ivory">
          <div className="border-b border-hairline px-5 py-3.5 flex items-center justify-between">
            <h2 className="text-[14px] font-semibold text-charcoal">
              Gmail Notification Status
            </h2>
            <span
              className={`border px-2 py-0.5 font-mono text-[10px] uppercase tracking-[0.06em] ${
                settings.notifications.configured_in_export_env
                  ? "border-forest/30 bg-forest-soft text-forest"
                  : "border-hairline-strong bg-panel text-graphite"
              }`}
            >
              {settings.notifications.configured_in_export_env
                ? "Configured"
                : "Not Configured in Build Env"}
            </span>
          </div>
          <div className="px-5 py-4 space-y-3 text-[13px]">
            <p className="text-graphite leading-relaxed">
              Provider: <strong className="text-charcoal">{settings.notifications.provider}</strong> (
              <code className="font-mono text-[12px]">
                {settings.notifications.smtp_host}:{settings.notifications.smtp_port}
              </code>
              ). Configure these secrets under GitHub{" "}
              <em>Settings → Secrets and variables → Actions</em>:
            </p>
            <ul className="space-y-1.5 border border-hairline bg-canvas p-3 font-mono text-[12px]">
              {settings.notifications.required_secrets.map((secretName) => {
                const missing = settings.notifications.missing_secret_names.includes(secretName);
                return (
                  <li key={secretName} className="flex items-center justify-between">
                    <span className="text-charcoal">{secretName}</span>
                    <span className={missing ? "text-stone" : "text-forest"}>
                      {missing ? "not set locally" : "present"}
                    </span>
                  </li>
                );
              })}
            </ul>
            <p className="text-[12px] text-stone">
              Note: GitHub Actions injects secrets only at workflow runtime, so static Netlify
              exports intentionally reflect build-time status without ever exposing credentials.
            </p>
          </div>
        </section>

        {/* Automation Schedule */}
        <section className="border border-hairline bg-ivory">
          <div className="border-b border-hairline px-5 py-3.5">
            <h2 className="text-[14px] font-semibold text-charcoal">
              Automation & Execution Parameters
            </h2>
          </div>
          <dl className="divide-y divide-hairline text-[13px]">
            <div className="flex justify-between gap-4 px-5 py-3">
              <dt className="text-stone">Daily Schedule (IST)</dt>
              <dd className="font-mono text-charcoal">{settings.schedule.daily_human_ist}</dd>
            </div>
            <div className="flex justify-between gap-4 px-5 py-3">
              <dt className="text-stone">Daily Cron (UTC)</dt>
              <dd className="font-mono text-charcoal">{settings.schedule.daily_cron_utc}</dd>
            </div>
            <div className="flex justify-between gap-4 px-5 py-3">
              <dt className="text-stone">Weekly Summary (IST)</dt>
              <dd className="font-mono text-charcoal">{settings.schedule.weekly_human_ist}</dd>
            </div>
            <div className="flex justify-between gap-4 px-5 py-3">
              <dt className="text-stone">Tasks per Scheduled Run</dt>
              <dd className="font-mono text-charcoal tabular-nums">
                {settings.schedule.max_tasks_per_run}
              </dd>
            </div>
            <div className="flex justify-between gap-4 px-5 py-3">
              <dt className="text-stone">Execution Timeout / Retries</dt>
              <dd className="font-mono text-charcoal tabular-nums">
                {settings.execution.default_timeout_seconds}s / {settings.execution.default_max_retries}
              </dd>
            </div>
          </dl>
        </section>

        {/* Hosting & Repository Integration */}
        <section className="border border-hairline bg-ivory">
          <div className="border-b border-hairline px-5 py-3.5">
            <h2 className="text-[14px] font-semibold text-charcoal">
              Hosting & GitHub Architecture
            </h2>
          </div>
          <dl className="divide-y divide-hairline text-[13px]">
            <div className="flex justify-between gap-4 px-5 py-3">
              <dt className="text-stone">Frontend Host</dt>
              <dd className="font-medium text-charcoal">{settings.hosting.frontend_platform}</dd>
            </div>
            <div className="flex justify-between gap-4 px-5 py-3">
              <dt className="text-stone">Publish Directory</dt>
              <dd className="font-mono text-charcoal">{settings.hosting.publish_directory}</dd>
            </div>
            <div className="flex justify-between gap-4 px-5 py-3">
              <dt className="text-stone">Runtime Backend Required</dt>
              <dd className="font-mono text-forest">
                {settings.hosting.runtime_backend_required ? "Yes" : "No (static export)"}
              </dd>
            </div>
            <div className="flex justify-between gap-4 px-5 py-3">
              <dt className="text-stone">Automation Bot Name</dt>
              <dd className="font-mono text-charcoal">{settings.github.bot_name}</dd>
            </div>
            <div className="flex justify-between gap-4 px-5 py-3">
              <dt className="text-stone">Snapshot Generated</dt>
              <dd className="font-mono text-stone tabular-nums">
                {formatTimestampShort(settings.generated_at)}
              </dd>
            </div>
          </dl>
        </section>

        {/* Local Browser Preferences */}
        <section className="border border-hairline bg-ivory">
          <div className="border-b border-hairline px-5 py-3.5 flex items-center justify-between">
            <h2 className="text-[14px] font-semibold text-charcoal">
              Workspace Display Preferences
            </h2>
            {savedNote && (
              <span className="font-mono text-[10.5px] uppercase tracking-[0.08em] text-forest">
                Saved locally
              </span>
            )}
          </div>
          <div className="p-5 space-y-4 text-[13px]">
            <div className="flex items-center justify-between gap-4">
              <label htmlFor="pref-metric" className="text-graphite">
                Default Benchmark Metric
              </label>
              <select
                id="pref-metric"
                value={prefs.defaultMetric}
                onChange={(e) =>
                  updatePref("defaultMetric", e.target.value as "mean_ms" | "peak_memory_kb")
                }
                className="border border-hairline bg-canvas px-2.5 py-1.5 font-mono text-[12px] text-charcoal"
              >
                <option value="mean_ms">Latency (ms)</option>
                <option value="peak_memory_kb">Peak Memory (KB)</option>
              </select>
            </div>
            <div className="flex items-center justify-between gap-4">
              <label htmlFor="pref-tz" className="text-graphite">
                Preferred Display Timezone
              </label>
              <select
                id="pref-tz"
                value={prefs.timezone}
                onChange={(e) => updatePref("timezone", e.target.value as "IST" | "UTC")}
                className="border border-hairline bg-canvas px-2.5 py-1.5 font-mono text-[12px] text-charcoal"
              >
                <option value="IST">IST (UTC+05:30)</option>
                <option value="UTC">UTC</option>
              </select>
            </div>
            <label className="flex items-center justify-between gap-4 cursor-pointer">
              <span className="text-graphite">Compact Table Density</span>
              <input
                type="checkbox"
                checked={prefs.compactTables}
                onChange={(e) => updatePref("compactTables", e.target.checked)}
                className="h-4 w-4 accent-[#2C4A3A]"
              />
            </label>
          </div>
        </section>
      </div>
    </div>
  );
}
