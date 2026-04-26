"use client";

import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { PerformancePoint } from "@/lib/types";

interface ChartPoint {
  ts: number;
  value: number;
  return: number;
}

export function PerformanceChart({ data }: { data: PerformancePoint[] }) {
  if (data.length === 0) {
    return (
      <div className="h-72 flex items-center justify-center text-text-secondary text-sm">
        No performance data yet — strategy may not have run long enough.
      </div>
    );
  }

  const points: ChartPoint[] = data.map((p) => ({
    ts: new Date(p.timestamp).getTime(),
    value: Number(p.vault_value),
    return: Number(p.cumulative_return),
  }));

  return (
    <div className="h-72">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={points} margin={{ top: 10, right: 10, bottom: 0, left: 0 }}>
          <defs>
            <linearGradient id="returnGradient" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#22d3ee" stopOpacity={0.35} />
              <stop offset="100%" stopColor="#22d3ee" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid stroke="#1f2937" strokeDasharray="3 3" />
          <XAxis
            dataKey="ts"
            type="number"
            domain={["dataMin", "dataMax"]}
            tickFormatter={(t) => new Date(t).toLocaleDateString(undefined, { month: "short", day: "numeric" })}
            stroke="#6b7280"
            tick={{ fontSize: 11 }}
          />
          <YAxis
            tickFormatter={(v) => `${v >= 0 ? "+" : ""}${Number(v).toFixed(1)}%`}
            stroke="#6b7280"
            tick={{ fontSize: 11 }}
            width={48}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: "#11151c",
              border: "1px solid #1f2937",
              borderRadius: "0.375rem",
              fontSize: "0.8125rem",
            }}
            labelFormatter={(t) => new Date(t).toLocaleString()}
            formatter={(value: number) => [`${value.toFixed(2)}%`, "Return"]}
          />
          <Area
            type="monotone"
            dataKey="return"
            stroke="#22d3ee"
            strokeWidth={1.5}
            fill="url(#returnGradient)"
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
