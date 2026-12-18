"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Activity, AlertTriangle, Bot, FlaskConical, RefreshCw, ShieldCheck } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useProjectWebSocket } from "@/lib/ws";
import {
  EmptyState,
  ErrorBanner,
  formatMetric,
  LiquidGlassCard,
  SkeletonCard,
  StatusBadge,
} from "@/components/ui/Primitives";
import { ServiceLatencyChart, SamplePoint } from "@/components/charts/TelemetryCharts";

interface OverviewItem {
  service: {
    id: number;
    name: string;
    slug: string;
    service_type: string;
    status: string;
    is_lab_service: boolean;
    last_checked_at: string | null;
  };
  latest_sample: {
    is_up: boolean;
    latency_ms: number | null;
    error_rate_pct: number | null;
    cpu_pct: number | null;
    memory_mb: number | null;
  } | null;
}

interface OverviewResponse {
  services: OverviewItem[];
  open_alerts_count: number;
  open_alerts: Array<{ id: number; title: string; severity: string; created_at: string }>;
}

export default function DashboardPage() {
  const { activeProject } = useAuth();
  const [overview, setOverview] = useState<OverviewResponse | null>(null);
  const [samples, setSamples] = useState<SamplePoint[]>([]);
  const [loading, setLoading] = useState(true);
  const [polling, setPolling] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!activeProject) return;
    try {
      setError(null);
      const data = await apiFetch<OverviewResponse>(
        `/api/v1/monitoring/projects/${activeProject.id}/overview`
      );
      setOverview(data);
      if (data.services.length > 0) {
        const firstId = data.services[0].service.id;
        const hist = await apiFetch<SamplePoint[]>(
          `/api/v1/monitoring/services/${firstId}/samples?limit=30`
        );
        setSamples(hist);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard overview");
    } finally {
      setLoading(false);
    }
  }, [activeProject]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  useProjectWebSocket(activeProject?.id, () => {
    void loadData();
  });

  const handlePollNow = async () => {
    if (!activeProject) return;
    setPolling(true);
    try {
      await apiFetch(`/api/v1/monitoring/projects/${activeProject.id}/poll`, { method: "POST" });
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Telemetry poll failed");
    } finally {
      setPolling(false);
    }
  };

  if (loading) {
    return (
      <div className="grid gap-5 md:grid-cols-4">
        <SkeletonCard />
        <SkeletonCard />
        <SkeletonCard />
        <SkeletonCard />
      </div>
    );
  }

  const services = overview?.services || [];
  const healthyCount = services.filter((s) => s.service.status === "healthy").length;
  const degradedCount = services.filter((s) => s.service.status === "degraded").length;
  const downCount = services.filter((s) => s.service.status === "down").length;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Reliability Command Center</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Real-time distributed infrastructure posture for {activeProject?.name}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={handlePollNow}
            disabled={polling}
            className="inline-flex items-center gap-2 rounded-xl bg-electric-600 px-4 py-2 text-xs font-semibold text-white hover:bg-electric-500 disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${polling ? "animate-spin" : ""}`} />
            {polling ? "Polling Services..." : "Poll Live Telemetry"}
          </button>
          <Link
            href="/simulations"
            className="inline-flex items-center gap-2 rounded-xl border border-purple-500/40 bg-purple-500/15 px-4 py-2 text-xs font-semibold text-purple-300 hover:bg-purple-500/25"
          >
            <FlaskConical className="h-3.5 w-3.5" />
            Failure Lab
          </Link>
        </div>
      </div>

      {error && <ErrorBanner message={error} onRetry={loadData} />}

      {/* KPI Row */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <LiquidGlassCard>
          <div className="text-xs text-slate-400">Registered Services</div>
          <div className="mt-2 text-3xl font-bold">{services.length}</div>
          <div className="mt-1 text-xs text-emerald-400">{healthyCount} healthy</div>
        </LiquidGlassCard>
        <LiquidGlassCard>
          <div className="text-xs text-slate-400">Degraded / Down</div>
          <div className="mt-2 text-3xl font-bold text-amber-400">
            {degradedCount + downCount}
          </div>
          <div className="mt-1 text-xs text-slate-400">
            {degradedCount} degraded • {downCount} down
          </div>
        </LiquidGlassCard>
        <LiquidGlassCard>
          <div className="text-xs text-slate-400">Open Alerts</div>
          <div className="mt-2 text-3xl font-bold text-rose-400">
            {overview?.open_alerts_count ?? 0}
          </div>
          <div className="mt-1 text-xs text-slate-400">Threshold & statistical</div>
        </LiquidGlassCard>
        <LiquidGlassCard>
          <div className="text-xs text-slate-400">Quick Actions</div>
          <div className="mt-3 flex flex-wrap gap-2">
            <Link href="/investigations" className="inline-flex items-center gap-1 rounded-lg bg-white/10 px-2.5 py-1 text-xs hover:bg-white/20">
              <Bot className="h-3.5 w-3.5 text-cyber-400" /> AI Agents
            </Link>
            <Link href="/recovery" className="inline-flex items-center gap-1 rounded-lg bg-white/10 px-2.5 py-1 text-xs hover:bg-white/20">
              <ShieldCheck className="h-3.5 w-3.5 text-emerald-400" /> Recovery
            </Link>
          </div>
        </LiquidGlassCard>
      </div>

      {/* Service Health Matrix */}
      <LiquidGlassCard>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-base font-semibold flex items-center gap-2">
            <Activity className="h-4 w-4 text-cyber-400" />
            Service Health Matrix
          </h2>
          <Link href="/monitoring" className="text-xs text-cyber-400 hover:underline">
            Full Telemetry View →
          </Link>
        </div>
        {services.length === 0 ? (
          <EmptyState title="No services registered" description="Register services in Live Monitoring." />
        ) : (
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
            {services.map((item) => (
              <div
                key={item.service.id}
                className="rounded-xl border border-white/10 bg-white/5 p-4 space-y-2"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-sm truncate">{item.service.name}</span>
                  <StatusBadge value={item.service.status} />
                </div>
                <div className="text-[11px] text-slate-400 flex items-center justify-between">
                  <span>{item.service.service_type}</span>
                  {item.service.is_lab_service && (
                    <span className="rounded bg-purple-500/20 px-1.5 py-0.5 text-[10px] text-purple-300">
                      LAB
                    </span>
                  )}
                </div>
                <div className="grid grid-cols-3 gap-2 pt-2 border-t border-white/10 text-xs">
                  <div>
                    <div className="text-[10px] text-slate-400">Latency</div>
                    <div className="font-medium">
                      {formatMetric(item.latest_sample?.latency_ms, " ms")}
                    </div>
                  </div>
                  <div>
                    <div className="text-[10px] text-slate-400">Errors</div>
                    <div className="font-medium">
                      {formatMetric(item.latest_sample?.error_rate_pct, "%")}
                    </div>
                  </div>
                  <div>
                    <div className="text-[10px] text-slate-400">CPU</div>
                    <div className="font-medium">
                      {formatMetric(item.latest_sample?.cpu_pct, "%")}
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </LiquidGlassCard>

      {/* Chart + Alerts */}
      <div className="grid gap-6 lg:grid-cols-3">
        <LiquidGlassCard className="lg:col-span-2">
          <h2 className="text-base font-semibold mb-3">
            Primary Service Telemetry Trend ({services[0]?.service.name || "N/A"})
          </h2>
          {samples.length === 0 ? (
            <EmptyState
              title="No telemetry samples yet"
              description="Click 'Poll Live Telemetry' to measure real service health and latency."
            />
          ) : (
            <ServiceLatencyChart samples={samples} />
          )}
        </LiquidGlassCard>

        <LiquidGlassCard>
          <h2 className="text-base font-semibold flex items-center gap-2 mb-3">
            <AlertTriangle className="h-4 w-4 text-amber-400" />
            Active Alerts
          </h2>
          {!overview?.open_alerts.length ? (
            <p className="text-sm text-slate-400 py-8 text-center">
              All monitored services are within configured thresholds.
            </p>
          ) : (
            <div className="space-y-2.5 max-h-64 overflow-y-auto">
              {overview.open_alerts.map((al) => (
                <div key={al.id} className="rounded-xl border border-white/10 bg-white/5 p-3 space-y-1">
                  <div className="flex items-center justify-between">
                    <StatusBadge value={al.severity} />
                    <span className="text-[10px] text-slate-400">
                      {new Date(al.created_at).toLocaleTimeString()}
                    </span>
                  </div>
                  <p className="text-xs font-medium">{al.title}</p>
                </div>
              ))}
            </div>
          )}
        </LiquidGlassCard>
      </div>
    </div>
  );
}
