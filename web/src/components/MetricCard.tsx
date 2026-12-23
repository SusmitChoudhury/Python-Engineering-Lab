import React from "react";

interface MetricCardProps {
  label: string;
  value: string | number;
  detail?: string;
  accent?: "forest" | "olive" | "terracotta" | "neutral";
}

const ACCENT_BAR: Record<NonNullable<MetricCardProps["accent"]>, string> = {
  forest: "border-t-forest",
  olive: "border-t-olive",
  terracotta: "border-t-terracotta",
  neutral: "border-t-hairline-strong",
};

export function MetricCard({
  label,
  value,
  detail,
  accent = "neutral",
}: MetricCardProps) {
  return (
    <div
      className={`border border-hairline border-t-2 ${ACCENT_BAR[accent]} bg-ivory px-4 py-4`}
    >
      <div className="font-mono text-[10px] uppercase tracking-[0.12em] text-stone">
        {label}
      </div>
      <div className="mt-2 font-mono text-[26px] font-semibold leading-none tracking-tight text-charcoal tabular-nums">
        {value}
      </div>
      {detail && <div className="mt-2 text-[12px] text-graphite leading-snug">{detail}</div>}
    </div>
  );
}
