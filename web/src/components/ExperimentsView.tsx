"use client";

import React, { useEffect, useMemo, useState } from "react";
import { Search } from "lucide-react";
import type { ExperimentItem } from "@/lib/types";
import { formatDuration, formatTimestampShort } from "@/lib/schedule";
import { StatusBadge } from "./StatusBadge";
import { CodeBlock } from "./CodeBlock";

export function ExperimentsView({ items }: { items: ExperimentItem[] }) {
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");
  const [selectedId, setSelectedId] = useState<string>(items[0]?.id ?? "");
  const [sourceCache, setSourceCache] = useState<Record<string, string>>({});
  const [loadingSource, setLoadingSource] = useState(false);

  useEffect(() => {
    try {
      const params = new URLSearchParams(window.location.search);
      const cat = params.get("category");
      if (cat && items.some((i) => i.category === cat)) {
        setCategory(cat);
      }
    } catch {
      // Ignore invalid URL query
    }
  }, [items]);

  const categories = useMemo(() => {
    const map = new Map<string, string>();
    for (const item of items) {
      map.set(item.category, item.category_label);
    }
    return Array.from(map.entries());
  }, [items]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return items.filter((item) => {
      if (category !== "all" && item.category !== category) return false;
      if (statusFilter !== "all" && item.status !== statusFilter) return false;
      if (!q) return true;
      return (
        item.id.toLowerCase().includes(q) ||
        item.title.toLowerCase().includes(q) ||
        item.description.toLowerCase().includes(q) ||
        item.category_label.toLowerCase().includes(q)
      );
    });
  }, [items, query, category, statusFilter]);

  const active = useMemo(() => {
    return filtered.find((i) => i.id === selectedId) ?? filtered[0] ?? null;
  }, [filtered, selectedId]);

  useEffect(() => {
    if (!active) return;
    if (active.source_code || sourceCache[active.id]) return;
    let cancelled = false;
    setLoadingSource(true);
    fetch(`/data/details/${active.id}.json`)
      .then((res) => (res.ok ? res.json() : Promise.reject(new Error(`HTTP ${res.status}`))))
      .then((payload: { source_code?: string }) => {
        if (!cancelled && typeof payload.source_code === "string") {
          setSourceCache((prev) => ({ ...prev, [active.id]: payload.source_code as string }));
        }
      })
      .catch(() => {
        if (!cancelled) {
          setSourceCache((prev) => ({
            ...prev,
            [active.id]: "# Source snapshot unavailable. Re-run `python -m lab export`.",
          }));
        }
      })
      .finally(() => {
        if (!cancelled) setLoadingSource(false);
      });
    return () => {
      cancelled = true;
    };
  }, [active, sourceCache]);

  const activeSource = active ? (active.source_code ?? sourceCache[active.id] ?? "") : "";

  return (
    <div className="space-y-6">
      <header className="border-b border-hairline pb-5">
        <div className="font-mono text-[10.5px] uppercase tracking-[0.14em] text-olive font-semibold">
          Experiment Library
        </div>
        <h1 className="mt-1 text-[28px] font-semibold tracking-tight text-charcoal">
          Curated Python Engineering Modules
        </h1>
        <p className="mt-1.5 text-[13.5px] text-graphite max-w-2xl">
          Inspect {items.length} real, tested implementations across {categories.length} engineering
          domains. Source code loads lazily per module to keep browsing fast.
        </p>
      </header>

      {/* Filter Bar */}
      <div className="flex flex-col gap-3 border border-hairline bg-ivory p-3.5 md:flex-row md:items-center">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-stone" />
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search by ID, title, or topic..."
            className="w-full border border-hairline bg-canvas py-2 pl-9 pr-3 text-[13px] text-charcoal placeholder:text-stone focus:border-forest focus:outline-none"
          />
        </div>
        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          aria-label="Filter by category"
          className="border border-hairline bg-canvas px-3 py-2 text-[13px] text-charcoal focus:border-forest focus:outline-none"
        >
          <option value="all">All categories ({items.length})</option>
          {categories.map(([id, label]) => (
            <option key={id} value={id}>
              {label}
            </option>
          ))}
        </select>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          aria-label="Filter by execution status"
          className="border border-hairline bg-canvas px-3 py-2 text-[13px] text-charcoal focus:border-forest focus:outline-none"
        >
          <option value="all">All statuses</option>
          <option value="completed">Completed</option>
          <option value="pending">Pending</option>
          <option value="failed">Failed</option>
        </select>
        <div className="font-mono text-[11px] text-stone tabular-nums shrink-0">
          {filtered.length} shown
        </div>
      </div>

      {/* Master-Detail Split */}
      <div className="grid gap-5 lg:grid-cols-12 items-start">
        {/* List */}
        <div className="lg:col-span-4 border border-hairline bg-ivory max-h-[760px] overflow-y-auto divide-y divide-hairline">
          {filtered.length === 0 ? (
            <div className="p-6 text-[13px] text-stone">
              No experiments match the active filters.
            </div>
          ) : (
            filtered.map((item) => {
              const selected = active?.id === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setSelectedId(item.id)}
                  className={`w-full text-left px-4 py-3.5 transition-colors border-l-2 ${
                    selected
                      ? "border-forest bg-panel/80"
                      : "border-transparent hover:bg-canvas/70"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-[11px] font-semibold text-forest">
                      {item.id}
                    </span>
                    <StatusBadge status={item.status} />
                  </div>
                  <div className="mt-1 text-[13.5px] font-medium text-charcoal leading-snug">
                    {item.title}
                  </div>
                  <div className="mt-1 flex items-center justify-between text-[11px] text-stone">
                    <span>{item.category_label}</span>
                    <span className="font-mono tabular-nums">{item.line_count} LOC</span>
                  </div>
                </button>
              );
            })
          )}
        </div>

        {/* Detail Inspector */}
        <div className="lg:col-span-8 space-y-5">
          {!active ? (
            <div className="border border-hairline bg-ivory p-8 text-[13px] text-stone">
              Select an experiment from the catalog to inspect documentation and source code.
            </div>
          ) : (
            <article className="border border-hairline bg-ivory">
              <div className="border-b border-hairline px-6 py-5">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="font-mono text-[11px] uppercase tracking-[0.12em] text-olive">
                    {active.id} · {active.category_label} · Priority P{active.priority}
                  </div>
                  <StatusBadge status={active.status} />
                </div>
                <h2 className="mt-1.5 text-[22px] font-semibold tracking-tight text-charcoal">
                  {active.title}
                </h2>
                <p className="mt-2 text-[13.5px] text-graphite leading-relaxed">
                  {active.problem_statement}
                </p>
                <div className="mt-4 grid gap-3 border-t border-hairline pt-4 sm:grid-cols-3 text-[12px]">
                  <div>
                    <div className="font-mono text-[10px] uppercase tracking-[0.1em] text-stone">
                      Source Module
                    </div>
                    <div className="mt-0.5 font-mono text-charcoal break-all">
                      {active.execution_script}
                    </div>
                  </div>
                  <div>
                    <div className="font-mono text-[10px] uppercase tracking-[0.1em] text-stone">
                      Time Complexity
                    </div>
                    <div className="mt-0.5 text-graphite">{active.time_complexity}</div>
                  </div>
                  <div>
                    <div className="font-mono text-[10px] uppercase tracking-[0.1em] text-stone">
                      Space Complexity
                    </div>
                    <div className="mt-0.5 text-graphite">{active.space_complexity}</div>
                  </div>
                </div>
              </div>

              <div className="space-y-6 px-6 py-5">
                <div>
                  <h3 className="font-mono text-[10.5px] uppercase tracking-[0.12em] text-stone font-semibold">
                    Technical Explanation
                  </h3>
                  <p className="mt-1.5 text-[13.5px] leading-relaxed text-graphite">
                    {active.explanation}
                  </p>
                </div>

                {/* Example I/O */}
                {(active.example_input || active.example_output) && (
                  <div className="grid gap-3 md:grid-cols-2">
                    <div className="border border-hairline bg-canvas p-3.5">
                      <div className="font-mono text-[10px] uppercase tracking-[0.1em] text-stone">
                        Example Input
                      </div>
                      <div className="mt-1 font-mono text-[12px] text-charcoal">
                        {active.example_input}
                      </div>
                    </div>
                    <div className="border border-hairline bg-canvas p-3.5">
                      <div className="font-mono text-[10px] uppercase tracking-[0.1em] text-stone">
                        Example Output
                      </div>
                      <div className="mt-1 font-mono text-[12px] text-charcoal">
                        {active.example_output}
                      </div>
                    </div>
                  </div>
                )}

                {/* Applications & Limitations */}
                <div className="grid gap-4 md:grid-cols-2">
                  <div>
                    <h3 className="font-mono text-[10.5px] uppercase tracking-[0.12em] text-forest font-semibold">
                      Practical Applications
                    </h3>
                    <ul className="mt-1.5 ml-4 list-disc space-y-1 text-[13px] text-graphite">
                      {active.applications.map((app, i) => (
                        <li key={i}>{app}</li>
                      ))}
                    </ul>
                  </div>
                  <div>
                    <h3 className="font-mono text-[10.5px] uppercase tracking-[0.12em] text-terracotta font-semibold">
                      Known Limitations
                    </h3>
                    <ul className="mt-1.5 ml-4 list-disc space-y-1 text-[13px] text-graphite">
                      {active.limitations.map((lim, i) => (
                        <li key={i}>{lim}</li>
                      ))}
                    </ul>
                  </div>
                </div>

                {/* Test Results */}
                <div className="border border-hairline bg-panel/45 p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="font-mono text-[10.5px] uppercase tracking-[0.12em] text-charcoal font-semibold">
                      Latest Autonomous Run & Verification
                    </h3>
                    <code className="font-mono text-[11px] text-graphite">{active.test_command}</code>
                  </div>
                  {active.latest_run ? (
                    <div className="mt-3 space-y-2">
                      <div className="flex flex-wrap gap-5 font-mono text-[12px] text-charcoal tabular-nums">
                        <span>
                          Passed: <strong className="text-forest">{active.latest_run.tests_passed}</strong>
                        </span>
                        <span>
                          Failed:{" "}
                          <strong
                            className={
                              active.latest_run.tests_failed > 0 ? "text-terracotta" : "text-graphite"
                            }
                          >
                            {active.latest_run.tests_failed}
                          </strong>
                        </span>
                        <span>Duration: {formatDuration(active.latest_run.duration_ms)}</span>
                        <span>Run: {formatTimestampShort(active.latest_run.started_at)}</span>
                      </div>
                      {active.latest_run.observations.length > 0 && (
                        <ul className="ml-4 list-disc space-y-1 text-[12.5px] text-graphite pt-1">
                          {active.latest_run.observations.map((obs, idx) => (
                            <li key={idx}>{obs}</li>
                          ))}
                        </ul>
                      )}
                    </div>
                  ) : (
                    <p className="mt-2 text-[12.5px] text-stone">
                      Queued for upcoming scheduled execution. Verified in the full repository test suite
                      (<code className="font-mono text-charcoal">{active.test_file}</code>).
                    </p>
                  )}
                </div>

                {/* Full Source Code */}
                <div>
                  <h3 className="mb-2 font-mono text-[10.5px] uppercase tracking-[0.12em] text-stone font-semibold">
                    Implementation Source ({active.line_count} lines)
                  </h3>
                  {activeSource ? (
                    <CodeBlock code={activeSource} filename={active.execution_script} />
                  ) : (
                    <div className="border border-hairline bg-panel/40 px-4 py-6 font-mono text-[12px] text-stone">
                      {loadingSource ? "Loading module source..." : "Select a module to inspect source code."}
                    </div>
                  )}
                </div>
              </div>
            </article>
          )}
        </div>
      </div>
    </div>
  );
}
