"use client";

import React from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { BenchmarkMeasurement } from "@/lib/types";

const SERIES_COLORS = ["#2C4A3A", "#667047", "#9E5338", "#4A4E48", "#8B816F"];

interface BenchmarkChartProps {
  measurements: BenchmarkMeasurement[];
  metric: "mean_ms" | "peak_memory_kb";
}

export function BenchmarkChart({ measurements, metric }: BenchmarkChartProps) {
  const sizes = Array.from(new Set(measurements.map((m) => m.input_size))).sort((a, b) => a - b);
  const impls = Array.from(new Set(measurements.map((m) => m.implementation)));
  const unit = metric === "mean_ms" ? "ms" : "KB";

  if (sizes.length > 1 && metric === "mean_ms") {
    const lineData = sizes.map((size) => {
      const point: Record<string, string | number> = { input_size: size.toLocaleString() };
      for (const impl of impls) {
        const hit = measurements.find((m) => m.input_size === size && m.implementation === impl);
        if (hit) point[impl] = hit.mean_ms;
      }
      return point;
    });

    return (
      <div className="h-[290px] w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={lineData} margin={{ top: 12, right: 20, bottom: 8, left: 4 }}>
            <CartesianGrid stroke="#E2DCD0" strokeDasharray="3 3" />
            <XAxis
              dataKey="input_size"
              tick={{ fill: "#4A4E48", fontSize: 11 }}
              stroke="#C7BFAE"
            />
            <YAxis
              tick={{ fill: "#4A4E48", fontSize: 11 }}
              stroke="#C7BFAE"
              unit={` ${unit}`}
              width={70}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: "#FCFBF7",
                border: "1px solid #C7BFAE",
                borderRadius: 0,
                fontSize: 12,
                color: "#1B1E1A",
              }}
              formatter={(value: number | string) => [`${Number(value).toFixed(4)} ${unit}`, ""]}
            />
            <Legend wrapperStyle={{ fontSize: 11, color: "#4A4E48" }} />
            {impls.map((impl, idx) => (
              <Line
                key={impl}
                type="monotone"
                dataKey={impl}
                stroke={SERIES_COLORS[idx % SERIES_COLORS.length]}
                strokeWidth={2}
                dot={{ r: 3.5 }}
                activeDot={{ r: 5 }}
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
    .map((m) => ({
      name: m.implementation,
      value: metric === "mean_ms" ? m.mean_ms : m.peak_memory_kb,
    }));

  return (
    <div className="h-[290px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={barData} margin={{ top: 12, right: 20, bottom: 26, left: 4 }}>
          <CartesianGrid stroke="#E2DCD0" strokeDasharray="3 3" vertical={false} />
          <XAxis
            dataKey="name"
            tick={{ fill: "#4A4E48", fontSize: 11 }}
            stroke="#C7BFAE"
            interval={0}
            angle={-12}
            textAnchor="end"
          />
          <YAxis
            tick={{ fill: "#4A4E48", fontSize: 11 }}
            stroke="#C7BFAE"
            width={72}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: "#FCFBF7",
              border: "1px solid #C7BFAE",
              borderRadius: 0,
              fontSize: 12,
              color: "#1B1E1A",
            }}
            formatter={(value: number | string) => [
              metric === "mean_ms" ? `${Number(value).toFixed(4)} ms` : `${Number(value).toFixed(2)} KB`,
              metric === "mean_ms" ? "Mean Latency" : "Peak Heap",
            ]}
          />
          <Bar dataKey="value" fill={metric === "mean_ms" ? "#2C4A3A" : "#667047"} maxBarSize={56} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
