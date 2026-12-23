import React from "react";
import type { TaskStatus } from "@/lib/types";

const STATUS_STYLES: Record<string, string> = {
  completed: "border-forest/30 bg-forest-soft text-forest",
  ok: "border-forest/30 bg-forest-soft text-forest",
  pending: "border-sky/30 bg-sky-soft text-sky",
  in_progress: "border-olive/35 bg-olive-soft text-olive",
  skipped: "border-hairline-strong bg-panel text-stone",
  failed: "border-terracotta/35 bg-terracotta-soft text-terracotta",
};

const STATUS_LABELS: Record<string, string> = {
  completed: "Completed",
  ok: "Passed",
  pending: "Queued",
  in_progress: "Running",
  skipped: "Skipped",
  failed: "Failed",
};

export function StatusBadge({ status }: { status: TaskStatus | string }) {
  const cls = STATUS_STYLES[status] ?? STATUS_STYLES.pending;
  const label = STATUS_LABELS[status] ?? status;
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 font-mono text-[11px] font-bold uppercase tracking-[0.05em] ${cls}`}
    >
      {label}
    </span>
  );
}
