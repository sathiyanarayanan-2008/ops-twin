"use client";

import React, { useCallback, useEffect, useState } from "react";
import { BarChart3, DollarSign, Info } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { PercentileBarChart } from "@/components/charts/TelemetryCharts";
import {
  ErrorBanner,
  formatMetric,
  LiquidGlassCard,
  SkeletonCard,
} from "@/components/ui/Primitives";

interface AnalyticsResponse {
  summary: {
    total_samples: number;
    availability_pct: number | null;
    p50_latency_ms: number | null;
    p95_latency_ms: number | null;
    p99_latency_ms: number | null;
    avg_error_rate_pct: number | null;
  };
  cost_estimation: {
    billing_data_available: boolean;
    pricing_basis: string;
    cpu_hourly_rate_usd: number;
    mem_gb_hourly_rate_usd: number;
    estimated_hourly_total_usd: number | null;
    estimated_monthly_total_usd: number | null;
    disclaimer: string;
  };
  services: Array<{
    service_id: number;
    service_slug: string;
    service_name: string;
    sample_count: number;
    availability_pct: number | null;
    p50_latency_ms: number | null;
    p95_latency_ms: number | null;
    p99_latency_ms: number | null;
    avg_error_rate_pct: number | null;
    avg_throughput_rps: number | null;
    avg_cpu_pct: number | null;
    avg_memory_mb: number | null;
    estimated_hourly_cost_usd: number | null;
  }>;
  recommendations: Array<{
    service_slug: string;
    category: string;
    severity: string;
    message: string;
  }>;
  latest_benchmark_comparison: Record<string, number | null> | null;
}

export default function AnalyticsPage() {
  const { activeProject } = useAuth();
  const [data, setData] = useState<AnalyticsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAnalytics = useCallback(async () => {
    if (!activeProject) return;
    try {
      setError(null);
      const res = await apiFetch<AnalyticsResponse>(`/api/v1/analytics/projects/${activeProject.id}`);
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load analytics");
    } finally {
      setLoading(false);
    }
  }, [activeProject]);

  useEffect(() => {
    void loadAnalytics();
  }, [loadAnalytics]);

  if (loading) return <SkeletonCard lines={7} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <BarChart3 className="h-6 w-6 text-cyber-400" />
          Cost & Performance Analytics
        </h1>
        <p className="text-sm text-slate-400">
          Computed P50/P95/P99 latency percentiles, availability, resource utilization, and estimated run-rate.
        </p>
      </div>

      {error && <ErrorBanner message={error} onRetry={loadAnalytics} />}

      {data && (
        <>
          <div className="flex items-start gap-3 rounded-xl border border-cyan-500/30 bg-cyan-500/10 px-4 py-3 text-xs text-cyan-200">
            <Info className="h-4 w-4 shrink-0 text-cyan-400 mt-0.5" />
            <div>
              <strong>Cost Transparency Notice:</strong> {data.cost_estimation.disclaimer}
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <LiquidGlassCard>
              <div className="text-xs text-slate-400">Measured Availability</div>
              <div className="mt-2 text-3xl font-bold text-emerald-400">
                {formatMetric(data.summary.availability_pct, "%")}
              </div>
              <div className="mt-1 text-xs text-slate-400">
                Across {data.summary.total_samples} telemetry samples
              </div>
            </LiquidGlassCard>
            <LiquidGlassCard>
              <div className="text-xs text-slate-400">P50 / P95 / P99 Latency</div>
              <div className="mt-2 text-xl font-bold">
                {formatMetric(data.summary.p50_latency_ms, "")} /{" "}
                {formatMetric(data.summary.p95_latency_ms, "")} /{" "}
                {formatMetric(data.summary.p99_latency_ms, " ms")}
              </div>
              <div className="mt-1 text-xs text-slate-400">Observed HTTP probes</div>
            </LiquidGlassCard>
            <LiquidGlassCard>
              <div className="text-xs text-slate-400">Mean Error Rate</div>
              <div className="mt-2 text-3xl font-bold text-amber-400">
                {formatMetric(data.summary.avg_error_rate_pct, "%")}
              </div>
            </LiquidGlassCard>
            <LiquidGlassCard>
              <div className="text-xs text-slate-400 flex items-center gap-1">
                <DollarSign className="h-3.5 w-3.5 text-cyber-400" />
                Est. Monthly Run-Rate
              </div>
              <div className="mt-2 text-3xl font-bold">
                {data.cost_estimation.estimated_monthly_total_usd !== null
                  ? `$${data.cost_estimation.estimated_monthly_total_usd.toFixed(2)}`
                  : "N/A"}
              </div>
              <div className="mt-1 text-[11px] text-slate-400">
                Estimated (user-supplied rates)
              </div>
            </LiquidGlassCard>
          </div>

          <LiquidGlassCard>
            <h2 className="text-sm font-semibold mb-3">Service Latency Percentiles (P50 / P95 / P99)</h2>
            <PercentileBarChart services={data.services} />
          </LiquidGlassCard>

          <LiquidGlassCard className="overflow-x-auto">
            <h2 className="text-sm font-semibold mb-3">Per-Service Efficiency Breakdown</h2>
            <table className="w-full text-left text-xs">
              <thead className="border-b border-white/10 text-slate-400">
                <tr>
                  <th className="py-2 pr-4">Service</th>
                  <th className="py-2 pr-4">Samples</th>
                  <th className="py-2 pr-4">Availability</th>
                  <th className="py-2 pr-4">P50</th>
                  <th className="py-2 pr-4">P95</th>
                  <th className="py-2 pr-4">P99</th>
                  <th className="py-2 pr-4">CPU</th>
                  <th className="py-2 pr-4">Memory</th>
                  <th className="py-2">Est. $/hr</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {data.services.map((s) => (
                  <tr key={s.service_id}>
                    <td className="py-2.5 pr-4 font-semibold">{s.service_name}</td>
                    <td className="py-2.5 pr-4">{s.sample_count}</td>
                    <td className="py-2.5 pr-4">{formatMetric(s.availability_pct, "%")}</td>
                    <td className="py-2.5 pr-4">{formatMetric(s.p50_latency_ms, " ms")}</td>
                    <td className="py-2.5 pr-4">{formatMetric(s.p95_latency_ms, " ms")}</td>
                    <td className="py-2.5 pr-4">{formatMetric(s.p99_latency_ms, " ms")}</td>
                    <td className="py-2.5 pr-4">{formatMetric(s.avg_cpu_pct, "%")}</td>
                    <td className="py-2.5 pr-4">{formatMetric(s.avg_memory_mb, " MB")}</td>
                    <td className="py-2.5">
                      {s.estimated_hourly_cost_usd !== null
                        ? `$${s.estimated_hourly_cost_usd.toFixed(4)}`
                        : "N/A"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </LiquidGlassCard>

          <div className="grid gap-5 md:grid-cols-2">
            <LiquidGlassCard>
              <h2 className="text-sm font-semibold mb-3">Resource & Reliability Recommendations</h2>
              {data.recommendations.length === 0 ? (
                <p className="text-xs text-slate-400">No efficiency issues flagged yet. Collect more samples to analyze utilization.</p>
              ) : (
                <div className="space-y-2 text-xs">
                  {data.recommendations.map((rec, idx) => (
                    <div key={idx} className="rounded-xl border border-white/10 bg-white/5 p-3">
                      <div className="font-semibold text-cyber-400">
                        {rec.service_slug} • {rec.category}
                      </div>
                      <div className="text-slate-300 mt-0.5">{rec.message}</div>
                    </div>
                  ))}
                </div>
              )}
            </LiquidGlassCard>

            <LiquidGlassCard>
              <h2 className="text-sm font-semibold mb-3">Latest Before/After Benchmark Comparison</h2>
              {!data.latest_benchmark_comparison ? (
                <p className="text-xs text-slate-400">
                  No benchmark executed yet. Run a controlled benchmark in the Evidence Center.
                </p>
              ) : (
                <div className="grid grid-cols-2 gap-3 text-xs">
                  <div className="rounded-xl bg-white/5 p-3">
                    <div className="text-slate-400">Baseline Latency</div>
                    <div className="text-lg font-bold">
                      {formatMetric(data.latest_benchmark_comparison.baseline_avg_latency_ms, " ms")}
                    </div>
                  </div>
                  <div className="rounded-xl bg-white/5 p-3">
                    <div className="text-slate-400">Degraded Latency</div>
                    <div className="text-lg font-bold text-rose-400">
                      {formatMetric(data.latest_benchmark_comparison.degraded_avg_latency_ms, " ms")}
                    </div>
                  </div>
                  <div className="rounded-xl bg-white/5 p-3">
                    <div className="text-slate-400">Recovered Latency</div>
                    <div className="text-lg font-bold text-emerald-400">
                      {formatMetric(data.latest_benchmark_comparison.recovered_avg_latency_ms, " ms")}
                    </div>
                  </div>
                  <div className="rounded-xl bg-white/5 p-3">
                    <div className="text-slate-400">Latency Recovery</div>
                    <div className="text-lg font-bold text-cyber-400">
                      {formatMetric(
                        data.latest_benchmark_comparison.latency_reduction_from_degraded_pct,
                        "%"
                      )}
                    </div>
                  </div>
                </div>
              )}
            </LiquidGlassCard>
          </div>
        </>
      )}
    </div>
  );
}
