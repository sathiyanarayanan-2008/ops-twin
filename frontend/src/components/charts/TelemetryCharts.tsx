"use client";

import React from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

export interface SamplePoint {
  recorded_at: string;
  latency_ms: number | null;
  error_rate_pct: number | null;
  cpu_pct: number | null;
  throughput_rps: number | null;
}

export function ServiceLatencyChart({ samples }: { samples: SamplePoint[] }) {
  const data = samples.map((s) => ({
    time: new Date(s.recorded_at).toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    }),
    latency_ms: s.latency_ms,
    error_rate_pct: s.error_rate_pct,
    cpu_pct: s.cpu_pct,
  }));

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data}>
          <defs>
            <linearGradient id="latGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#22d3ee" stopOpacity={0.45} />
              <stop offset="95%" stopColor="#22d3ee" stopOpacity={0.02} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.15)" />
          <XAxis dataKey="time" tick={{ fontSize: 11, fill: "#94a3b8" }} />
          <YAxis tick={{ fontSize: 11, fill: "#94a3b8" }} />
          <Tooltip
            contentStyle={{
              backgroundColor: "#060d1f",
              border: "1px solid rgba(34,211,238,0.25)",
              borderRadius: "10px",
              fontSize: "12px",
            }}
          />
          <Legend />
          <Area
            type="monotone"
            dataKey="latency_ms"
            name="Latency (ms)"
            stroke="#22d3ee"
            fill="url(#latGrad)"
            connectNulls={false}
          />
          <Area
            type="monotone"
            dataKey="error_rate_pct"
            name="Error Rate (%)"
            stroke="#f43f5e"
            fill="rgba(244,63,94,0.15)"
            connectNulls={false}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

export function PercentileBarChart({
  services,
}: {
  services: Array<{
    service_slug: string;
    p50_latency_ms: number | null;
    p95_latency_ms: number | null;
    p99_latency_ms: number | null;
  }>;
}) {
  const data = services.map((s) => ({
    name: s.service_slug,
    P50: s.p50_latency_ms ?? 0,
    P95: s.p95_latency_ms ?? 0,
    P99: s.p99_latency_ms ?? 0,
  }));

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.15)" />
          <XAxis dataKey="name" tick={{ fontSize: 11, fill: "#94a3b8" }} />
          <YAxis tick={{ fontSize: 11, fill: "#94a3b8" }} />
          <Tooltip
            contentStyle={{
              backgroundColor: "#060d1f",
              border: "1px solid rgba(96,165,250,0.25)",
              borderRadius: "10px",
              fontSize: "12px",
            }}
          />
          <Legend />
          <Bar dataKey="P50" fill="#22d3ee" radius={[6, 6, 0, 0]} />
          <Bar dataKey="P95" fill="#3b82f6" radius={[6, 6, 0, 0]} />
          <Bar dataKey="P99" fill="#8b5cf6" radius={[6, 6, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
