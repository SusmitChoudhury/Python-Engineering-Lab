"use client";

import React from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { BenchmarkMeasurement } from "@/lib/types";

const SERIES_COLORS = ["#15803D", "#0284C7", "#D97706", "#DC2626", "#334155", "#0F766E"];

interface BenchmarkChartProps {
  measurements: BenchmarkMeasurement[];
  metric: "mean_ms" | "peak_memory_kb";
  scaleMode?: "auto" | "log" | "linear";
}

function shortLabel(text: string, maxLen = 20): string {
  return text.length > maxLen ? `${text.slice(0, maxLen - 1)}…` : text;
}

export function BenchmarkChart({
  measurements,
  metric,
  scaleMode = "auto",
}: BenchmarkChartProps) {
  const sizes = Array.from(new Set(measurements.map((m) => m.input_size))).sort((a, b) => a - b);
  const impls = Array.from(new Set(measurements.map((m) => m.implementation)));
  const unit = metric === "mean_ms" ? "ms" : "KB";

  const positiveValues = measurements
    .map((m) => (metric === "mean_ms" ? m.mean_ms : m.peak_memory_kb))
    .filter((v) => v > 0);
  const ratio =
    positiveValues.length > 0 ? Math.max(...positiveValues) / Math.min(...positiveValues) : 1;
  const useLog = scaleMode === "log" || (scaleMode === "auto" && ratio > 20);

  if (sizes.length > 1 && metric === "mean_ms") {
    const lineData = sizes.map((size) => {
      const point: Record<string, string | number> = { input_size: size.toLocaleString() };
      for (const impl of impls) {
        const hit = measurements.find((m) => m.input_size === size && m.implementation === impl);
        if (hit) point[impl] = useLog ? Math.max(hit.mean_ms, 0.001) : hit.mean_ms;
      }
      return point;
    });

    return (
      <div className="h-[330px] w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={lineData} margin={{ top: 16, right: 24, bottom: 16, left: 10 }}>
            <CartesianGrid stroke="#E2E8F0" strokeDasharray="3 3" />
            <XAxis
              dataKey="input_size"
              tick={{ fill: "#334155", fontSize: 12, fontWeight: 600 }}
              stroke="#CBD5E1"
            />
            <YAxis
              scale={useLog ? "log" : "auto"}
              domain={useLog ? ["auto", "auto"] : [0, "auto"]}
              tick={{ fill: "#334155", fontSize: 12 }}
              stroke="#CBD5E1"
              unit={` ${unit}`}
              width={78}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: "#FFFFFF",
                border: "1px solid #CBD5E1",
                borderRadius: 10,
                fontSize: 13,
                color: "#0F172A",
              }}
              formatter={(value: number | string) => [`${Number(value).toFixed(4)} ${unit}`, ""]}
            />
            <Legend wrapperStyle={{ fontSize: 12.5, paddingTop: 10 }} />
            {impls.map((impl, idx) => (
              <Line
                key={impl}
                type="monotone"
                dataKey={impl}
                stroke={SERIES_COLORS[idx % SERIES_COLORS.length]}
                strokeWidth={2.8}
                dot={{ r: 4.5 }}
                activeDot={{ r: 6.5 }}
              />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>
    );
  }

  const largestSize = Math.max(...sizes);
  const barData = measurements
    .filter((m) => m.input_size === largestSize)
    .sort((a, b) =>
      metric === "mean_ms" ? a.mean_ms - b.mean_ms : a.peak_memory_kb - b.peak_memory_kb
    )
    .map((m) => ({
      fullName: m.implementation,
      name: shortLabel(m.implementation, 22),
      value: useLog
        ? Math.max(metric === "mean_ms" ? m.mean_ms : m.peak_memory_kb, 0.001)
        : metric === "mean_ms"
          ? m.mean_ms
          : m.peak_memory_kb,
    }));

  return (
    <div className="h-[330px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={barData} margin={{ top: 16, right: 24, bottom: 32, left: 10 }}>
          <CartesianGrid stroke="#E2E8F0" strokeDasharray="3 3" vertical={false} />
          <XAxis
            dataKey="name"
            tick={{ fill: "#334155", fontSize: 12, fontWeight: 600 }}
            stroke="#CBD5E1"
            interval={0}
            angle={barData.length > 3 ? -12 : 0}
            textAnchor={barData.length > 3 ? "end" : "middle"}
            height={56}
          />
          <YAxis
            scale={useLog ? "log" : "auto"}
            domain={useLog ? ["auto", "auto"] : [0, "auto"]}
            tick={{ fill: "#334155", fontSize: 12 }}
            stroke="#CBD5E1"
            width={78}
            unit={` ${unit}`}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: "#FFFFFF",
              border: "1px solid #CBD5E1",
              borderRadius: 10,
              fontSize: 13,
              color: "#0F172A",
            }}
            labelFormatter={(_, payload) => payload?.[0]?.payload?.fullName ?? ""}
            formatter={(value: number | string) => [
              metric === "mean_ms" ? `${Number(value).toFixed(4)} ms` : `${Number(value).toFixed(2)} KB`,
              metric === "mean_ms" ? "Mean Latency" : "Peak Heap",
            ]}
          />
          <Bar dataKey="value" maxBarSize={68} radius={[6, 6, 0, 0]}>
            {barData.map((_, idx) => (
              <Cell key={idx} fill={SERIES_COLORS[idx % SERIES_COLORS.length]} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
