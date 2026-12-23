"use client";

import React, { useEffect, useState } from "react";
import { Pause, Play, Sparkles, Terminal } from "lucide-react";

interface RacerItem {
  name: string;
  mean_ms: number;
}

interface LabAnimatorProps {
  totalExperiments: number;
  completedExperiments: number;
  benchTitle?: string;
  racers?: RacerItem[];
}

const STEPS = [
  {
    id: 1,
    title: "1. Pick Today's Task",
    plain: "Picks 1 unrun module from our 372-experiment queue cleanly without duplicates.",
    badge: "Registry",
    color: "bg-sky text-white",
    ring: "border-sky bg-sky-soft/50",
  },
  {
    id: 2,
    title: "2. Run Real Python",
    plain: "Executes the Python script inside an isolated subprocess with timeout protection.",
    badge: "Python 3.12",
    color: "bg-olive text-white",
    ring: "border-olive bg-olive-soft/60",
  },
  {
    id: 3,
    title: "3. Verify With Pytest",
    plain: "Runs real unit tests to prove correctness — never marks broken code as green.",
    badge: "Pytest Gate",
    color: "bg-forest text-white",
    ring: "border-forest bg-forest-soft/60",
  },
  {
    id: 4,
    title: "4. Measure Speed",
    plain: "Times execution speed and memory usage so we know which algorithm really wins.",
    badge: "Benchmarks",
    color: "bg-sky text-white",
    ring: "border-sky bg-sky-soft/50",
  },
  {
    id: 5,
    title: "5. GitHub PR & Email",
    plain: "Publishes reports, opens a GitHub PR, updates Netlify, and sends a Gmail alert.",
    badge: "Auto Delivery",
    color: "bg-terracotta text-white",
    ring: "border-terracotta bg-terracotta-soft/50",
  },
];

export function LabAnimator({
  totalExperiments,
  completedExperiments,
  benchTitle = "Algorithm Speed Comparison",
  racers = [
    { name: "Binary Search", mean_ms: 0.019 },
    { name: "Exponential Search", mean_ms: 0.024 },
    { name: "Jump Search", mean_ms: 0.36 },
    { name: "Linear Search", mean_ms: 11.1 },
  ],
}: LabAnimatorProps) {
  const [mode, setMode] = useState<"pipeline" | "race" | "pygame">("pipeline");
  const [playing, setPlaying] = useState(true);
  const [activeStep, setActiveStep] = useState(0);
  const [raceTick, setRaceTick] = useState(0);

  useEffect(() => {
    if (!playing) return;
    if (mode === "pipeline") {
      const id = window.setInterval(() => {
        setActiveStep((prev) => (prev + 1) % STEPS.length);
      }, 1500);
      return () => window.clearInterval(id);
    }
    if (mode === "race") {
      const id = window.setInterval(() => {
        setRaceTick((prev) => (prev + 1) % 100);
      }, 45);
      return () => window.clearInterval(id);
    }
    return undefined;
  }, [playing, mode]);

  const sortedRacers = [...racers].sort((a, b) => a.mean_ms - b.mean_ms).slice(0, 4);
  const fastestMs = sortedRacers[0]?.mean_ms || 0.01;
  const barColors = ["bg-forest", "bg-sky", "bg-olive", "bg-terracotta"];

  return (
    <section className="rounded-2xl border border-hairline bg-ivory p-5 md:p-6 shadow-sm">
      <div className="flex flex-col gap-4 border-b border-hairline pb-4 md:flex-row md:items-center md:justify-between">
        <div>
          <div className="inline-flex items-center gap-1.5 font-mono text-[11px] font-bold uppercase tracking-[0.12em] text-sky">
            <Sparkles className="h-3.5 w-3.5" /> Interactive Visual Walkthrough
          </div>
          <h2 className="mt-1 text-[20px] font-bold tracking-tight text-charcoal">
            Watch How Python Engineering Lab Works
          </h2>
          <p className="mt-0.5 text-[14px] text-graphite">
            Designed so anyone can understand the full daily workflow — zero jargon required.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setMode("pipeline")}
            className={`rounded-lg px-3.5 py-2 text-[13px] font-semibold transition-colors ${
              mode === "pipeline"
                ? "bg-charcoal text-white"
                : "bg-panel text-graphite hover:text-charcoal"
            }`}
          >
            1. Daily Flow
          </button>
          <button
            type="button"
            onClick={() => setMode("race")}
            className={`rounded-lg px-3.5 py-2 text-[13px] font-semibold transition-colors ${
              mode === "race"
                ? "bg-charcoal text-white"
                : "bg-panel text-graphite hover:text-charcoal"
            }`}
          >
            2. Live Speed Race
          </button>
          <button
            type="button"
            onClick={() => setMode("pygame")}
            className={`rounded-lg px-3.5 py-2 text-[13px] font-semibold transition-colors ${
              mode === "pygame"
                ? "bg-charcoal text-white"
                : "bg-panel text-graphite hover:text-charcoal"
            }`}
          >
            3. Pygame Studio
          </button>
          {mode !== "pygame" && (
            <button
              type="button"
              onClick={() => setPlaying((p) => !p)}
              aria-label={playing ? "Pause animation" : "Play animation"}
              className="inline-flex items-center gap-1.5 rounded-lg border border-hairline bg-ivory px-3 py-2 text-[13px] font-semibold text-charcoal hover:bg-panel"
            >
              {playing ? <Pause className="h-4 w-4 text-terracotta" /> : <Play className="h-4 w-4 text-forest" />}
              {playing ? "Pause" : "Play"}
            </button>
          )}
        </div>
      </div>

      {/* Mode 1: Interactive 5-Step Pipeline Animation */}
      {mode === "pipeline" && (
        <div className="mt-5 space-y-4">
          <div className="grid gap-3 md:grid-cols-5">
            {STEPS.map((step, idx) => {
              const isActive = idx === activeStep;
              return (
                <button
                  key={step.id}
                  type="button"
                  onClick={() => {
                    setActiveStep(idx);
                    setPlaying(false);
                  }}
                  className={`rounded-xl border-2 p-4 text-left transition-all ${
                    isActive
                      ? `${step.ring} shadow-md -translate-y-0.5`
                      : "border-hairline bg-canvas/70 hover:bg-panel/60"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className={`rounded-full px-2.5 py-0.5 font-mono text-[10.5px] font-bold ${step.color}`}>
                      {step.badge}
                    </span>
                    {isActive && (
                      <span className="h-2.5 w-2.5 rounded-full bg-forest animate-ping" />
                    )}
                  </div>
                  <div className="mt-3 text-[15px] font-bold text-charcoal">{step.title}</div>
                  <p className="mt-1.5 text-[13px] leading-relaxed text-graphite">{step.plain}</p>
                </button>
              );
            })}
          </div>
          <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-panel/80 px-4 py-3 text-[13px] text-graphite">
            <span>
              <strong className="text-charcoal">Currently Highlighting Step {activeStep + 1}:</strong>{" "}
              {STEPS[activeStep].plain}
            </span>
            <span className="font-mono text-[12px] font-bold text-forest">
              {completedExperiments}/{totalExperiments} modules verified
            </span>
          </div>
        </div>
      )}

      {/* Mode 2: Real Benchmark Speed Race */}
      {mode === "race" && (
        <div className="mt-5 space-y-4">
          <div className="flex items-center justify-between">
            <div className="text-[14px] font-bold text-charcoal">{benchTitle}</div>
            <span className="font-mono text-[12px] text-stone">
              Shorter time = reaches 100% first
            </span>
          </div>
          <div className="space-y-3">
            {sortedRacers.map((racer, idx) => {
              const relSpeed = Math.max(0.18, 1.0 - Math.log10(racer.mean_ms / fastestMs + 1.0) * 0.34);
              const pct = Math.min(100, Math.round((raceTick / 100) * 125 * relSpeed));
              const isWinner = idx === 0 && pct >= 98;
              return (
                <div key={racer.name} className="rounded-xl border border-hairline bg-canvas/70 p-3">
                  <div className="flex items-center justify-between text-[13.5px]">
                    <span className="font-semibold text-charcoal">{racer.name}</span>
                    <span className="font-mono text-[12.5px] font-bold text-graphite">
                      {racer.mean_ms.toFixed(3)} ms
                      {isWinner && (
                        <span className="ml-2 rounded-full bg-forest-soft px-2 py-0.5 text-[10.5px] text-forest">
                          FASTEST
                        </span>
                      )}
                    </span>
                  </div>
                  <div className="mt-2 h-3 w-full overflow-hidden rounded-full bg-panel">
                    <div
                      className={`h-full rounded-full transition-all duration-75 ${barColors[idx % barColors.length]}`}
                      style={{ width: `${Math.max(4, pct)}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Mode 3: Real Pygame Preview GIF + Desktop Command */}
      {mode === "pygame" && (
        <div className="mt-5 grid gap-5 lg:grid-cols-12 lg:items-center">
          <div className="lg:col-span-8 overflow-hidden rounded-xl border-2 border-charcoal bg-[#090D16]">
            <img
              src="/charts/pygame_preview.gif"
              alt="Pygame Live Visualizer Recording"
              className="w-full h-auto block"
            />
          </div>
          <div className="lg:col-span-4 space-y-3 rounded-xl border border-hairline bg-canvas p-5">
            <div className="inline-flex items-center gap-1.5 font-mono text-[11px] font-bold uppercase tracking-[0.08em] text-forest">
              <Terminal className="h-4 w-4" /> Real Pygame Desktop Mode
            </div>
            <h3 className="text-[16px] font-bold text-charcoal">
              Rendered Directly With Python + Pygame
            </h3>
            <p className="text-[13.5px] leading-relaxed text-graphite">
              Our platform also includes a native <strong>Pygame</strong> desktop visualizer (`lab/visualizer_pygame.py`)
              reading live benchmark &amp; registry JSON data.
            </p>
            <div className="rounded-lg bg-charcoal p-3 font-mono text-[12px] text-white">
              python -m lab animate
            </div>
            <p className="text-[12px] text-stone">
              Press <kbd className="rounded border px-1.5 py-0.5 font-mono">SPACE</kbd> inside the Pygame window to switch between Pipeline Flow and Benchmark Speed Race.
            </p>
          </div>
        </div>
      )}
    </section>
  );
}
