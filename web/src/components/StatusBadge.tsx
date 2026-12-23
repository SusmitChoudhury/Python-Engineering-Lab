import React from "react";
import type { TaskStatus } from "@/lib/types";

const STATUS_STYLES: Record<string, string> = {
  completed: "border-forest/30 bg-forest-soft text-forest",
  ok: "border-forest/30 bg-forest-soft text-forest",
  pending: "border-hairline-strong bg-panel text-graphite",
  in_progress: "border-olive/40 bg-olive-soft text-olive",
  skipped: "border-hairline-strong bg-canvas text-stone",
  failed: "border-terracotta/40 bg-terracotta-soft text-terracotta",
};

const STATUS_LABELS: Record<string, string> = {
  completed: "Completed",
  ok: "Passed",
  pending: "Pending",
  in_progress: "Running",
  skipped: "Skipped",
  failed: "Failed",
};

export function StatusBadge({ status }: { status: TaskStatus | string }) {
  const cls = STATUS_STYLES[status] ?? STATUS_STYLES.pending;
  const label = STATUS_LABELS[status] ?? status;
  return (
    <span
      className={`inline-flex items-center border px-2 py-0.5 font-mono text-[10.5px] font-medium uppercase tracking-[0.06em] ${cls}`}
    >
      {label}
    </span>
  );
}
