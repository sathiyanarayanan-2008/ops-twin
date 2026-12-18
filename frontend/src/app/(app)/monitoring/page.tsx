"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Activity, Plus, RefreshCw, Sliders } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { ServiceLatencyChart, SamplePoint } from "@/components/charts/TelemetryCharts";
import {
  EmptyState,
  ErrorBanner,
  formatMetric,
  LiquidGlassCard,
  SkeletonCard,
  StatusBadge,
} from "@/components/ui/Primitives";

interface ServiceRecord {
  id: number;
  name: string;
  slug: string;
  service_type: string;
  base_url: string;
  status: string;
  is_lab_service: boolean;
  latency_threshold_ms: number;
  error_rate_threshold_pct: number;
  cpu_threshold_pct: number;
}

interface OverviewItem {
  service: ServiceRecord;
  latest_sample: {
    is_up: boolean;
    http_status: number | null;
    latency_ms: number | null;
    error_rate_pct: number | null;
    throughput_rps: number | null;
    cpu_pct: number | null;
    memory_mb: number | null;
    uptime_seconds: number | null;
    raw_error: string | null;
  } | null;
}

export default function MonitoringPage() {
  const { activeProject, user } = useAuth();
  const [items, setItems] = useState<OverviewItem[]>([]);
  const [selectedServiceId, setSelectedServiceId] = useState<number | null>(null);
  const [samples, setSamples] = useState<SamplePoint[]>([]);
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [loading, setLoading] = useState(true);
  const [polling, setPolling] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Register Service Modal/Form state
  const [showRegister, setShowRegister] = useState(false);
  const [newName, setNewName] = useState("");
  const [newSlug, setNewSlug] = useState("");
  const [newType, setNewType] = useState<"api" | "frontend" | "worker" | "database">("api");
  const [newUrl, setNewUrl] = useState("");
  const [formMsg, setFormMsg] = useState<string | null>(null);

  // Threshold editor
  const [latThresh, setLatThresh] = useState(250);
  const [errThresh, setErrThresh] = useState(5);
  const [cpuThresh, setCpuThresh] = useState(85);

  const loadMonitoring = useCallback(async () => {
    if (!activeProject) return;
    try {
      setError(null);
      const res = await apiFetch<{ services: OverviewItem[] }>(
        `/api/v1/monitoring/projects/${activeProject.id}/overview`
      );
      setItems(res.services);
      const targetId =
        selectedServiceId && res.services.some((i) => i.service.id === selectedServiceId)
          ? selectedServiceId
          : res.services[0]?.service.id ?? null;

      if (targetId) {
        setSelectedServiceId(targetId);
        const match = res.services.find((i) => i.service.id === targetId)?.service;
        if (match) {
          setLatThresh(match.latency_threshold_ms);
          setErrThresh(match.error_rate_threshold_pct);
          setCpuThresh(match.cpu_threshold_pct);
        }
        const hist = await apiFetch<SamplePoint[]>(
          `/api/v1/monitoring/services/${targetId}/samples?limit=40`
        );
        setSamples(hist);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load monitoring data");
    } finally {
      setLoading(false);
    }
  }, [activeProject, selectedServiceId]);

  useEffect(() => {
    void loadMonitoring();
  }, [loadMonitoring]);

  useEffect(() => {
    if (!autoRefresh || !activeProject) return;
    const timer = setInterval(() => {
      if (typeof document !== "undefined" && document.hidden) return;
      void loadMonitoring();
    }, 6000);
    return () => clearInterval(timer);
  }, [autoRefresh, activeProject, loadMonitoring]);

  const handlePoll = async () => {
    if (!activeProject) return;
    setPolling(true);
    try {
      await apiFetch(`/api/v1/monitoring/projects/${activeProject.id}/poll`, { method: "POST" });
      await loadMonitoring();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Poll failed");
    } finally {
      setPolling(false);
    }
  };

  const handleRegisterService = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeProject) return;
    setFormMsg(null);
    setError(null);
    try {
      await apiFetch(`/api/v1/projects/${activeProject.id}/services`, {
        method: "POST",
        body: JSON.stringify({
          name: newName,
          slug: newSlug,
          service_type: newType,
          base_url: newUrl,
        }),
      });
      setFormMsg("Service registered and SSRF-validated.");
      setNewName("");
      setNewSlug("");
      setNewUrl("");
      setShowRegister(false);
      await loadMonitoring();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Service registration failed");
    }
  };

  const handleSaveThresholds = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedServiceId) return;
    try {
      await apiFetch(`/api/v1/services/${selectedServiceId}/thresholds`, {
        method: "PATCH",
        body: JSON.stringify({
          latency_threshold_ms: Number(latThresh),
          error_rate_threshold_pct: Number(errThresh),
          cpu_threshold_pct: Number(cpuThresh),
        }),
      });
      setFormMsg("Thresholds updated.");
      await loadMonitoring();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Threshold update failed");
    }
  };

  if (loading) return <SkeletonCard lines={6} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Activity className="h-6 w-6 text-cyber-400" />
            Live Infrastructure Monitoring
          </h1>
          <p className="text-sm text-slate-400">
            Real HTTP health checks and process metrics. Missing telemetry renders as N/A (never fabricated as 0).
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <label className="inline-flex items-center gap-2 rounded-xl border border-white/15 bg-white/5 px-3 py-2 text-xs">
            <input
              type="checkbox"
              checked={autoRefresh}
              onChange={(e) => setAutoRefresh(e.target.checked)}
              className="accent-cyan-400"
            />
            Auto-Refresh (6s)
          </label>
          <button
            onClick={handlePoll}
            disabled={polling}
            className="inline-flex items-center gap-2 rounded-xl bg-electric-600 px-4 py-2 text-xs font-semibold text-white hover:bg-electric-500 disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${polling ? "animate-spin" : ""}`} />
            Poll Now
          </button>
          {user?.role !== "viewer" && (
            <button
              onClick={() => setShowRegister((s) => !s)}
              className="inline-flex items-center gap-2 rounded-xl border border-cyber-400/40 bg-cyber-500/10 px-4 py-2 text-xs font-semibold text-cyber-400 hover:bg-cyber-500/20"
            >
              <Plus className="h-3.5 w-3.5" />
              Register Service
            </button>
          )}
        </div>
      </div>

      {error && <ErrorBanner message={error} onRetry={loadMonitoring} />}
      {formMsg && (
        <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-300">
          {formMsg}
        </div>
      )}

      {showRegister && (
        <LiquidGlassCard>
          <h2 className="text-sm font-semibold mb-3">Register Monitored Public HTTPS/HTTP Service (SSRF-Protected)</h2>
          <form onSubmit={handleRegisterService} className="grid gap-3 md:grid-cols-4">
            <input
              required
              placeholder="Display Name"
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              className="rounded-xl border border-white/15 bg-navy-900 px-3 py-2 text-xs text-white"
            />
            <input
              required
              pattern="^[a-z0-9-]+$"
              placeholder="slug-lowercase"
              value={newSlug}
              onChange={(e) => setNewSlug(e.target.value)}
              className="rounded-xl border border-white/15 bg-navy-900 px-3 py-2 text-xs text-white"
            />
            <select
              value={newType}
              onChange={(e) => setNewType(e.target.value as "api" | "frontend" | "worker" | "database")}
              className="rounded-xl border border-white/15 bg-navy-900 px-3 py-2 text-xs text-white"
            >
              <option value="api">API</option>
              <option value="frontend">Frontend</option>
              <option value="worker">Worker</option>
              <option value="database">Database Service</option>
            </select>
            <input
              required
              placeholder="https://status.example.com"
              value={newUrl}
              onChange={(e) => setNewUrl(e.target.value)}
              className="rounded-xl border border-white/15 bg-navy-900 px-3 py-2 text-xs text-white"
            />
            <div className="md:col-span-4 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowRegister(false)}
                className="rounded-xl border border-white/15 px-4 py-2 text-xs"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="rounded-xl bg-electric-600 px-4 py-2 text-xs font-semibold text-white"
              >
                Save Service
              </button>
            </div>
          </form>
        </LiquidGlassCard>
      )}

      {/* Services Table */}
      <LiquidGlassCard className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-white/10 text-slate-400">
            <tr>
              <th className="py-2.5 pr-4">Service</th>
              <th className="py-2.5 pr-4">Status</th>
              <th className="py-2.5 pr-4">HTTP</th>
              <th className="py-2.5 pr-4">Latency</th>
              <th className="py-2.5 pr-4">Error Rate</th>
              <th className="py-2.5 pr-4">Throughput</th>
              <th className="py-2.5 pr-4">CPU</th>
              <th className="py-2.5 pr-4">Memory</th>
              <th className="py-2.5">Uptime</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {items.map(({ service, latest_sample }) => (
              <tr
                key={service.id}
                onClick={() => setSelectedServiceId(service.id)}
                className={`cursor-pointer transition hover:bg-white/5 ${
                  selectedServiceId === service.id ? "bg-electric-600/15" : ""
                }`}
              >
                <td className="py-3 pr-4 font-semibold">
                  {service.name}
                  <div className="text-[10px] text-slate-400 font-normal">{service.slug}</div>
                </td>
                <td className="py-3 pr-4">
                  <StatusBadge value={service.status} />
                </td>
                <td className="py-3 pr-4">{latest_sample?.http_status ?? "N/A"}</td>
                <td className="py-3 pr-4">{formatMetric(latest_sample?.latency_ms, " ms")}</td>
                <td className="py-3 pr-4">{formatMetric(latest_sample?.error_rate_pct, "%")}</td>
                <td className="py-3 pr-4">{formatMetric(latest_sample?.throughput_rps, " rps", 2)}</td>
                <td className="py-3 pr-4">{formatMetric(latest_sample?.cpu_pct, "%")}</td>
                <td className="py-3 pr-4">{formatMetric(latest_sample?.memory_mb, " MB")}</td>
                <td className="py-3">{formatMetric(latest_sample?.uptime_seconds, "s", 0)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </LiquidGlassCard>

      {/* Historical Chart & Thresholds */}
      <div className="grid gap-6 lg:grid-cols-3">
        <LiquidGlassCard className="lg:col-span-2">
          <h2 className="text-sm font-semibold mb-3">Historical Latency & Error Rate</h2>
          {samples.length === 0 ? (
            <EmptyState title="No historical samples" description="Click Poll Now to start collecting telemetry." />
          ) : (
            <ServiceLatencyChart samples={samples} />
          )}
        </LiquidGlassCard>

        <LiquidGlassCard>
          <h2 className="text-sm font-semibold flex items-center gap-2 mb-3">
            <Sliders className="h-4 w-4 text-cyber-400" />
            Alert Thresholds
          </h2>
          <form onSubmit={handleSaveThresholds} className="space-y-3 text-xs">
            <div>
              <label className="block text-slate-400 mb-1">Latency Threshold (ms)</label>
              <input
                type="number"
                value={latThresh}
                onChange={(e) => setLatThresh(Number(e.target.value))}
                disabled={user?.role === "viewer"}
                className="w-full rounded-xl border border-white/15 bg-navy-900 px-3 py-2 text-white"
              />
            </div>
            <div>
              <label className="block text-slate-400 mb-1">Error Rate Threshold (%)</label>
              <input
                type="number"
                step="0.1"
                value={errThresh}
                onChange={(e) => setErrThresh(Number(e.target.value))}
                disabled={user?.role === "viewer"}
                className="w-full rounded-xl border border-white/15 bg-navy-900 px-3 py-2 text-white"
              />
            </div>
            <div>
              <label className="block text-slate-400 mb-1">CPU Threshold (%)</label>
              <input
                type="number"
                value={cpuThresh}
                onChange={(e) => setCpuThresh(Number(e.target.value))}
                disabled={user?.role === "viewer"}
                className="w-full rounded-xl border border-white/15 bg-navy-900 px-3 py-2 text-white"
              />
            </div>
            {user?.role !== "viewer" && (
              <button
                type="submit"
                className="w-full rounded-xl bg-electric-600 py-2 font-semibold text-white hover:bg-electric-500"
              >
                Update Thresholds
              </button>
            )}
          </form>
        </LiquidGlassCard>
      </div>
    </div>
  );
}
