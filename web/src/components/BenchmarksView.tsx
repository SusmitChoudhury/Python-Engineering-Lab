"use client";

import React, { useEffect, useState } from "react";
import { Award } from "lucide-react";
import type { BenchmarkSuite } from "@/lib/types";
import { formatTimestampShort } from "@/lib/schedule";
import { BenchmarkChart } from "./BenchmarkChart";

export function BenchmarksView({ suites }: { suites: BenchmarkSuite[] }) {
  const [selectedId, setSelectedId] = useState(suites[0]?.id ?? "");
  const [metric, setMetric] = useState<"mean_ms" | "peak_memory_kb">("mean_ms");
  const [scaleMode, setScaleMode] = useState<"auto" | "log" | "linear">("auto");

  useEffect(() => {
    try {
      const raw = window.localStorage.getItem("python_lab_ui_prefs_v1");
      if (raw) {
        const parsed = JSON.parse(raw) as { defaultMetric?: string };
        if (parsed.defaultMetric === "peak_memory_kb" || parsed.defaultMetric === "mean_ms") {
          setMetric(parsed.defaultMetric);
        }
      }
    } catch {
      // Ignore unavailable storage
    }
  }, []);

  const active = suites.find((s) => s.id === selectedId) ?? suites[0] ?? null;

  const largestSize = active
    ? Math.max(...active.measurements.map((m) => m.input_size))
    : 0;
  const largestRows = active
    ? active.measurements.filter((m) => m.input_size === largestSize)
    : [];
  const fastest = largestRows.length
    ? [...largestRows].sort((a, b) => a.mean_ms - b.mean_ms)[0]
    : null;
  const slowest = largestRows.length
    ? [...largestRows].sort((a, b) => b.mean_ms - a.mean_ms)[0]
    : null;
  const winFactor =
    fastest && slowest && fastest.mean_ms > 0 ? slowest.mean_ms / fastest.mean_ms : 1;

  return (
    <div className="space-y-7">
      <header className="border-b border-hairline pb-5">
        <div className="font-mono text-[11px] font-bold uppercase tracking-[0.14em] text-sky">
          Benchmark Centre
        </div>
        <h1 className="mt-1 text-[30px] font-bold tracking-tight text-charcoal">
          Algorithm &amp; Data Structure Speed Comparisons
        </h1>
        <p className="mt-1.5 max-w-2xl text-[14.5px] text-graphite leading-relaxed">
          Real execution times measured with <code className="font-mono">time.perf_counter_ns()</code>{" "}
          and Python heap usage captured via <code className="font-mono">tracemalloc</code>. Shorter
          bars and lower curves mean faster, lighter code.
        </p>
      </header>

      {suites.length === 0 ? (
        <div className="rounded-xl border border-hairline bg-ivory p-8 text-[14px] text-stone">
          No benchmark suites have been recorded yet. Execute{" "}
          <code className="font-mono text-charcoal">python -m lab benchmark --all</code>.
        </div>
      ) : (
        <>
          {/* Suite Tabs */}
          <div className="flex flex-wrap gap-2.5">
            {suites.map((suite) => {
              const isSelected = active?.id === suite.id;
              return (
                <button
                  key={suite.id}
                  type="button"
                  onClick={() => setSelectedId(suite.id)}
                  className={`rounded-xl border px-4 py-2.5 text-left transition-all ${
                    isSelected
                      ? "border-forest bg-forest text-white shadow-sm"
                      : "border-hairline bg-ivory text-graphite hover:border-sky hover:text-charcoal"
                  }`}
                >
                  <div
                    className={`font-mono text-[10.5px] font-bold uppercase tracking-[0.08em] ${
                      isSelected ? "text-forest-soft" : "text-stone"
                    }`}
                  >
                    {suite.category.replace("_", " ")}
                  </div>
                  <div className="font-mono text-[13px] font-semibold">{suite.id}</div>
                </button>
              );
            })}
          </div>

          {active && (
            <div className="space-y-6">
              {/* Plain-English Speed Winner Takeaway */}
              {fastest && slowest && (
                <div className="flex flex-col gap-3 rounded-xl border border-forest/25 bg-forest-soft/60 px-5 py-4 md:flex-row md:items-center md:justify-between">
                  <div className="flex items-start gap-3">
                    <Award className="h-6 w-6 shrink-0 text-forest mt-0.5" />
                    <div>
                      <div className="font-mono text-[11px] font-bold uppercase tracking-[0.08em] text-forest">
                        Fastest Winner (n = {largestSize.toLocaleString()})
                      </div>
                      <p className="mt-0.5 text-[15px] font-semibold text-charcoal">
                        {fastest.implementation} finished in{" "}
                        <span className="font-mono text-forest">
                          {fastest.mean_ms.toFixed(3)} ms
                        </span>
                        {winFactor > 1.2 && (
                          <>
                            {" "}
                            —{" "}
                            <span className="font-bold text-sky">
                              {winFactor.toFixed(1)}x faster
                            </span>{" "}
                            than {slowest.implementation} ({slowest.mean_ms.toFixed(3)} ms)
                          </>
                        )}
                        .
                      </p>
                    </div>
                  </div>
                </div>
              )}

              {/* Interactive Chart Card */}
              <section className="rounded-xl border border-hairline bg-ivory shadow-sm overflow-hidden">
                <div className="flex flex-col gap-3 border-b border-hairline px-6 py-4 lg:flex-row lg:items-center lg:justify-between">
                  <div>
                    <h2 className="text-[19px] font-bold tracking-tight text-charcoal">
                      {active.title}
                    </h2>
                    <p className="mt-1 text-[13.5px] text-graphite">{active.description}</p>
                  </div>
                  <div className="flex flex-wrap items-center gap-2 shrink-0">
                    <div className="flex rounded-lg border border-hairline bg-canvas p-1">
                      <button
                        type="button"
                        onClick={() => setMetric("mean_ms")}
                        className={`rounded-md px-3 py-1.5 font-mono text-[11.5px] font-bold uppercase tracking-[0.05em] ${
                          metric === "mean_ms"
                            ? "bg-forest text-white"
                            : "text-graphite hover:text-charcoal"
                        }`}
                      >
                        Speed (ms)
                      </button>
                      <button
                        type="button"
                        onClick={() => setMetric("peak_memory_kb")}
                        className={`rounded-md px-3 py-1.5 font-mono text-[11.5px] font-bold uppercase tracking-[0.05em] ${
                          metric === "peak_memory_kb"
                            ? "bg-sky text-white"
                            : "text-graphite hover:text-charcoal"
                        }`}
                      >
                        Memory (KB)
                      </button>
                    </div>
                    <div className="flex rounded-lg border border-hairline bg-canvas p-1">
                      {(["auto", "log", "linear"] as const).map((s) => (
                        <button
                          key={s}
                          type="button"
                          onClick={() => setScaleMode(s)}
                          className={`rounded-md px-2.5 py-1.5 font-mono text-[11px] font-bold uppercase ${
                            scaleMode === s
                              ? "bg-charcoal text-white"
                              : "text-stone hover:text-charcoal"
                          }`}
                        >
                          {s}
                        </button>
                      ))}
                    </div>
                  </div>
                </div>
                <div className="p-5">
                  <BenchmarkChart
                    measurements={active.measurements}
                    metric={metric}
                    scaleMode={scaleMode}
                  />
                </div>
                <div className="border-t border-hairline bg-panel/60 px-6 py-3 flex flex-wrap gap-x-6 gap-y-1 font-mono text-[12px] text-graphite">
                  <span>Python {active.environment.python_version}</span>
                  <span>NumPy {active.environment.numpy_version}</span>
                  <span>Pandas {active.environment.pandas_version}</span>
                  <span>{active.environment.cpu_count} CPUs</span>
                  <span>{formatTimestampShort(active.executed_at)}</span>
                </div>
              </section>

              {/* Raw Measurements Table */}
              <section className="rounded-xl border border-hairline bg-ivory shadow-sm overflow-hidden">
                <div className="border-b border-hairline px-5 py-3.5">
                  <h3 className="text-[15px] font-bold text-charcoal">
                    Measured Raw Data ({active.measurements.length} runs)
                  </h3>
                </div>
                <div className="overflow-x-auto">
                  <table className="min-w-full divide-y divide-hairline text-[13px] tabular-nums">
                    <thead className="bg-panel/80">
                      <tr>
                        <th className="px-4 py-2.5 text-left font-mono text-[10.5px] font-bold uppercase tracking-[0.08em] text-stone">
                          Implementation
                        </th>
                        <th className="px-4 py-2.5 text-right font-mono text-[10.5px] font-bold uppercase tracking-[0.08em] text-stone">
                          Input (n)
                        </th>
                        <th className="px-4 py-2.5 text-right font-mono text-[10.5px] font-bold uppercase tracking-[0.08em] text-stone">
                          Mean (ms)
                        </th>
                        <th className="px-4 py-2.5 text-right font-mono text-[10.5px] font-bold uppercase tracking-[0.08em] text-stone">
                          Median (ms)
                        </th>
                        <th className="px-4 py-2.5 text-right font-mono text-[10.5px] font-bold uppercase tracking-[0.08em] text-stone">
                          P95 (ms)
                        </th>
                        <th className="px-4 py-2.5 text-right font-mono text-[10.5px] font-bold uppercase tracking-[0.08em] text-stone">
                          Peak Mem (KB)
                        </th>
                        <th className="px-4 py-2.5 text-right font-mono text-[10.5px] font-bold uppercase tracking-[0.08em] text-stone">
                          Speedup
                        </th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-hairline">
                      {active.measurements.map((m, i) => (
                        <tr key={`${m.implementation}-${m.input_size}-${i}`} className="hover:bg-canvas/70">
                          <td className="px-4 py-3 font-semibold text-charcoal">
                            {m.implementation}
                          </td>
                          <td className="px-4 py-3 text-right font-mono text-graphite">
                            {m.input_size.toLocaleString()}
                          </td>
                          <td className="px-4 py-3 text-right font-mono font-semibold text-charcoal">
                            {m.mean_ms.toFixed(4)}
                          </td>
                          <td className="px-4 py-3 text-right font-mono text-graphite">
                            {m.median_ms.toFixed(4)}
                          </td>
                          <td className="px-4 py-3 text-right font-mono text-graphite">
                            {m.p95_ms.toFixed(4)}
                          </td>
                          <td className="px-4 py-3 text-right font-mono text-graphite">
                            {m.peak_memory_kb.toFixed(2)}
                          </td>
                          <td className="px-4 py-3 text-right font-mono font-bold text-forest">
                            {m.speedup_vs_slowest.toFixed(2)}x
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>

              {/* Observations + Static Matplotlib Artifact */}
              <div className="grid gap-6 lg:grid-cols-12">
                <section className="lg:col-span-5 rounded-xl border border-hairline bg-ivory p-5 shadow-sm">
                  <h3 className="font-mono text-[11px] font-bold uppercase tracking-[0.12em] text-sky">
                    Key Engineering Takeaways
                  </h3>
                  <ul className="mt-3 ml-4 list-disc space-y-2.5 text-[14px] leading-relaxed text-graphite">
                    {active.observations.map((obs, idx) => (
                      <li key={idx}>{obs}</li>
                    ))}
                  </ul>
                </section>
                {active.chart_web_path && (
                  <section className="lg:col-span-7 rounded-xl border border-hairline bg-ivory p-4 shadow-sm">
                    <div className="pb-2.5 font-mono text-[11px] font-bold uppercase tracking-[0.08em] text-stone">
                      Matplotlib High-DPI Export ({active.chart_filename})
                    </div>
                    <img
                      src={active.chart_web_path}
                      alt={active.title}
                      className="w-full h-auto block rounded-lg border border-hairline"
                    />
                  </section>
                )}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
