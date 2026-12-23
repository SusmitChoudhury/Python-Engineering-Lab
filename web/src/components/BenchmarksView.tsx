"use client";

import React, { useEffect, useState } from "react";
import type { BenchmarkSuite } from "@/lib/types";
import { formatTimestampShort } from "@/lib/schedule";
import { BenchmarkChart } from "./BenchmarkChart";

export function BenchmarksView({ suites }: { suites: BenchmarkSuite[] }) {
  const [selectedId, setSelectedId] = useState(suites[0]?.id ?? "");
  const [metric, setMetric] = useState<"mean_ms" | "peak_memory_kb">("mean_ms");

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

  return (
    <div className="space-y-7">
      <header className="border-b border-hairline pb-5">
        <div className="font-mono text-[10.5px] uppercase tracking-[0.14em] text-olive font-semibold">
          Benchmark Centre
        </div>
        <h1 className="mt-1 text-[28px] font-semibold tracking-tight text-charcoal">
          Algorithm & Data Structure Performance
        </h1>
        <p className="mt-1.5 max-w-2xl text-[13.5px] text-graphite">
          Repeatable measurements collected via <code className="font-mono">time.perf_counter_ns()</code>{" "}
          and <code className="font-mono">tracemalloc</code> with explicit warmup iterations and
          recorded runtime environment metadata.
        </p>
      </header>

      {suites.length === 0 ? (
        <div className="border border-hairline bg-ivory p-8 text-[13px] text-stone">
          No benchmark suites have been recorded yet. Execute{" "}
          <code className="font-mono text-charcoal">python -m lab benchmark --all</code>.
        </div>
      ) : (
        <>
          {/* Suite Tabs */}
          <div className="flex flex-wrap gap-2">
            {suites.map((suite) => {
              const isSelected = active?.id === suite.id;
              return (
                <button
                  key={suite.id}
                  type="button"
                  onClick={() => setSelectedId(suite.id)}
                  className={`border px-3.5 py-2 text-left transition-colors ${
                    isSelected
                      ? "border-forest bg-forest text-ivory"
                      : "border-hairline bg-ivory text-graphite hover:border-hairline-strong hover:text-charcoal"
                  }`}
                >
                  <div className={`font-mono text-[10px] uppercase tracking-[0.08em] ${isSelected ? "text-ivory/75" : "text-stone"}`}>
                    {suite.category.replace("_", " ")}
                  </div>
                  <div className="font-mono text-[12px] font-medium">{suite.id}</div>
                </button>
              );
            })}
          </div>

          {active && (
            <div className="space-y-6">
              {/* Interactive Chart Card */}
              <section className="border border-hairline bg-ivory">
                <div className="flex flex-col gap-3 border-b border-hairline px-6 py-4 md:flex-row md:items-center md:justify-between">
                  <div>
                    <h2 className="text-[18px] font-semibold tracking-tight text-charcoal">
                      {active.title}
                    </h2>
                    <p className="mt-1 text-[13px] text-graphite">{active.description}</p>
                  </div>
                  <div className="flex shrink-0 border border-hairline bg-canvas p-0.5">
                    <button
                      type="button"
                      onClick={() => setMetric("mean_ms")}
                      className={`px-3 py-1.5 font-mono text-[10.5px] uppercase tracking-[0.06em] ${
                        metric === "mean_ms"
                          ? "bg-ivory text-charcoal font-semibold border border-hairline"
                          : "text-stone hover:text-charcoal"
                      }`}
                    >
                      Latency (ms)
                    </button>
                    <button
                      type="button"
                      onClick={() => setMetric("peak_memory_kb")}
                      className={`px-3 py-1.5 font-mono text-[10.5px] uppercase tracking-[0.06em] ${
                        metric === "peak_memory_kb"
                          ? "bg-ivory text-charcoal font-semibold border border-hairline"
                          : "text-stone hover:text-charcoal"
                      }`}
                    >
                      Memory (KB)
                    </button>
                  </div>
                </div>
                <div className="p-5">
                  <BenchmarkChart measurements={active.measurements} metric={metric} />
                </div>
                <div className="border-t border-hairline bg-panel/50 px-6 py-3 flex flex-wrap gap-x-6 gap-y-1 font-mono text-[11px] text-graphite">
                  <span>Python {active.environment.python_version}</span>
                  <span>NumPy {active.environment.numpy_version}</span>
                  <span>Pandas {active.environment.pandas_version}</span>
                  <span>{active.environment.cpu_count} CPUs</span>
                  <span>{formatTimestampShort(active.executed_at)}</span>
                </div>
              </section>

              {/* Raw Measurements Table */}
              <section className="border border-hairline bg-ivory">
                <div className="border-b border-hairline px-5 py-3.5">
                  <h3 className="text-[14px] font-semibold text-charcoal">
                    Measured Raw Data ({active.measurements.length} runs)
                  </h3>
                </div>
                <div className="overflow-x-auto">
                  <table className="min-w-full divide-y divide-hairline text-[12.5px] tabular-nums">
                    <thead className="bg-panel/70">
                      <tr>
                        <th className="px-4 py-2.5 text-left font-mono text-[10px] uppercase tracking-[0.08em] text-stone">
                          Implementation
                        </th>
                        <th className="px-4 py-2.5 text-right font-mono text-[10px] uppercase tracking-[0.08em] text-stone">
                          n
                        </th>
                        <th className="px-4 py-2.5 text-right font-mono text-[10px] uppercase tracking-[0.08em] text-stone">
                          Mean (ms)
                        </th>
                        <th className="px-4 py-2.5 text-right font-mono text-[10px] uppercase tracking-[0.08em] text-stone">
                          Median (ms)
                        </th>
                        <th className="px-4 py-2.5 text-right font-mono text-[10px] uppercase tracking-[0.08em] text-stone">
                          P95 (ms)
                        </th>
                        <th className="px-4 py-2.5 text-right font-mono text-[10px] uppercase tracking-[0.08em] text-stone">
                          Peak Mem (KB)
                        </th>
                        <th className="px-4 py-2.5 text-right font-mono text-[10px] uppercase tracking-[0.08em] text-stone">
                          Speedup
                        </th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-hairline">
                      {active.measurements.map((m, i) => (
                        <tr key={`${m.implementation}-${m.input_size}-${i}`} className="hover:bg-canvas/60">
                          <td className="px-4 py-2.5 font-medium text-charcoal">
                            {m.implementation}
                          </td>
                          <td className="px-4 py-2.5 text-right font-mono text-graphite">
                            {m.input_size.toLocaleString()}
                          </td>
                          <td className="px-4 py-2.5 text-right font-mono text-charcoal">
                            {m.mean_ms.toFixed(4)}
                          </td>
                          <td className="px-4 py-2.5 text-right font-mono text-graphite">
                            {m.median_ms.toFixed(4)}
                          </td>
                          <td className="px-4 py-2.5 text-right font-mono text-graphite">
                            {m.p95_ms.toFixed(4)}
                          </td>
                          <td className="px-4 py-2.5 text-right font-mono text-graphite">
                            {m.peak_memory_kb.toFixed(2)}
                          </td>
                          <td className="px-4 py-2.5 text-right font-mono font-semibold text-forest">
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
                <section className="lg:col-span-5 border border-hairline bg-ivory p-5">
                  <h3 className="font-mono text-[10.5px] uppercase tracking-[0.12em] text-olive font-semibold">
                    Engineering Observations
                  </h3>
                  <ul className="mt-3 ml-4 list-disc space-y-2 text-[13.5px] leading-relaxed text-graphite">
                    {active.observations.map((obs, idx) => (
                      <li key={idx}>{obs}</li>
                    ))}
                  </ul>
                </section>
                {active.chart_web_path && (
                  <section className="lg:col-span-7 border border-hairline bg-ivory p-3">
                    <div className="px-2 pb-2 font-mono text-[10px] uppercase tracking-[0.1em] text-stone">
                      Matplotlib Export Artifact ({active.chart_filename})
                    </div>
                    <img
                      src={active.chart_web_path}
                      alt={active.title}
                      className="w-full h-auto block border border-hairline"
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
