import React from "react";

interface MetricCardProps {
  label: string;
  value: string | number;
  detail?: string;
  accent?: "forest" | "olive" | "sky" | "terracotta" | "neutral";
}

const ACCENT_BAR: Record<NonNullable<MetricCardProps["accent"]>, string> = {
  forest: "border-t-forest bg-ivory",
  olive: "border-t-olive bg-ivory",
  sky: "border-t-sky bg-ivory",
  terracotta: "border-t-terracotta bg-ivory",
  neutral: "border-t-charcoal bg-ivory",
};

const VALUE_COLOR: Record<NonNullable<MetricCardProps["accent"]>, string> = {
  forest: "text-forest",
  olive: "text-olive",
  sky: "text-sky",
  terracotta: "text-terracotta",
  neutral: "text-charcoal",
};

export function MetricCard({
  label,
  value,
  detail,
  accent = "neutral",
}: MetricCardProps) {
  return (
    <div
      className={`rounded-xl border border-hairline border-t-4 ${ACCENT_BAR[accent]} px-4 py-4 shadow-sm`}
    >
      <div className="font-mono text-[11px] font-bold uppercase tracking-[0.08em] text-stone">
        {label}
      </div>
      <div
        className={`mt-2 font-mono text-[30px] font-bold leading-none tracking-tight tabular-nums ${VALUE_COLOR[accent]}`}
      >
        {value}
      </div>
      {detail && (
        <div className="mt-2.5 text-[13px] font-medium text-graphite leading-snug">{detail}</div>
      )}
    </div>
  );
}
