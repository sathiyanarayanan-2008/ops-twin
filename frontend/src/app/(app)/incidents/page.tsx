"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AlertOctagon, Bot, CheckCircle, Plus, Sparkles } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import {
  EmptyState,
  ErrorBanner,
  LiquidGlassCard,
  SkeletonCard,
  StatusBadge,
} from "@/components/ui/Primitives";

interface Incident {
  id: number;
  service_id: number;
  title: string;
  severity: string;
  status: string;
  summary: string;
  probable_root_cause: string;
  recommended_action: string;
  investigation_mode: string;
  is_simulation_related: boolean;
  opened_at: string;
}

interface ServiceItem {
  id: number;
  name: string;
  slug: string;
}

export default function IncidentsPage() {
  const router = useRouter();
  const { activeProject, user } = useAuth();
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [services, setServices] = useState<ServiceItem[]>([]);
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [severityFilter, setSeverityFilter] = useState<string>("");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [sweepMsg, setSweepMsg] = useState<string | null>(null);

  const [showCreate, setShowCreate] = useState(false);
  const [serviceId, setServiceId] = useState<number>(0);
  const [title, setTitle] = useState("");
  const [severity, setSeverity] = useState<"low" | "medium" | "high" | "critical">("high");
  const [summary, setSummary] = useState("");

  const loadData = useCallback(async () => {
    if (!activeProject) return;
    try {
      setError(null);
      const query = statusFilter ? `?status_filter=${statusFilter}` : "";
      const [incList, svcList] = await Promise.all([
        apiFetch<Incident[]>(`/api/v1/incidents/projects/${activeProject.id}${query}`),
        apiFetch<ServiceItem[]>(`/api/v1/projects/${activeProject.id}/services`),
      ]);
      setIncidents(incList);
      setServices(svcList);
      if (!serviceId && svcList.length > 0) setServiceId(svcList[0].id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load incidents");
    } finally {
      setLoading(false);
    }
  }, [activeProject, statusFilter, serviceId]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleAnomalySweep = async () => {
    if (!activeProject) return;
    setSweepMsg(null);
    try {
      const res = await apiFetch<{ services_analyzed: number; results: Array<{ status: string; anomalies: unknown[] }> }>(
        `/api/v1/anomalies/projects/${activeProject.id}/detect`,
        { method: "POST" }
      );
      const found = res.results.reduce((acc, r) => acc + r.anomalies.length, 0);
      const insufficient = res.results.filter((r) => r.status === "insufficient_history").length;
      setSweepMsg(
        `Analyzed ${res.services_analyzed} services: ${found} statistical anomaly alert(s) detected` +
          (insufficient > 0 ? ` (${insufficient} awaiting min baseline sample window).` : ".")
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Anomaly sweep failed");
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeProject) return;
    try {
      await apiFetch(`/api/v1/incidents/projects/${activeProject.id}`, {
        method: "POST",
        body: JSON.stringify({ service_id: serviceId, title, severity, summary }),
      });
      setTitle("");
      setSummary("");
      setShowCreate(false);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create incident");
    }
  };

  const handleInvestigate = async (id: number) => {
    setBusyId(id);
    try {
      await apiFetch(`/api/v1/incidents/${id}/investigate`, { method: "POST" });
      router.push(`/investigations?incidentId=${id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Investigation failed");
    } finally {
      setBusyId(null);
    }
  };

  const handleResolve = async (id: number) => {
    setBusyId(id);
    try {
      await apiFetch(`/api/v1/incidents/${id}/resolve`, { method: "POST" });
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Resolve failed");
    } finally {
      setBusyId(null);
    }
  };

  if (loading) return <SkeletonCard lines={6} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <AlertOctagon className="h-6 w-6 text-rose-400" />
            Incident Management & Anomaly Detection
          </h1>
          <p className="text-sm text-slate-400">
            Track reliability incidents, run statistical z-score sweeps, and launch 6-agent AI investigations.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <input
            aria-label="Search incidents"
            placeholder="Search title or cause..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="rounded-xl border border-white/15 bg-navy-900 px-3 py-2 text-xs text-white"
          />
          <select
            aria-label="Filter incident severity"
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            className="rounded-xl border border-white/15 bg-navy-900 px-3 py-2 text-xs text-white"
          >
            <option value="">All Severities</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>
          <select
            aria-label="Filter incident status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-xl border border-white/15 bg-navy-900 px-3 py-2 text-xs text-white"
          >
            <option value="">All Statuses</option>
            <option value="open">Open</option>
            <option value="investigated">Investigated</option>
            <option value="resolved">Resolved</option>
          </select>

          {user?.role !== "viewer" && (
            <>
              <button
                onClick={handleAnomalySweep}
                className="inline-flex items-center gap-1.5 rounded-xl border border-cyber-400/40 bg-cyber-500/10 px-3.5 py-2 text-xs font-semibold text-cyber-400 hover:bg-cyber-500/20"
              >
                <Sparkles className="h-3.5 w-3.5" />
                Run Anomaly Sweep
              </button>
              <button
                onClick={() => setShowCreate((s) => !s)}
                className="inline-flex items-center gap-1.5 rounded-xl bg-electric-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-electric-500"
              >
                <Plus className="h-3.5 w-3.5" />
                New Incident
              </button>
            </>
          )}
        </div>
      </div>

      {error && <ErrorBanner message={error} onRetry={loadData} />}
      {sweepMsg && (
        <div className="rounded-xl border border-cyber-400/30 bg-cyber-500/10 px-4 py-2.5 text-xs text-cyber-300">
          {sweepMsg}
        </div>
      )}

      {showCreate && (
        <LiquidGlassCard>
          <h2 className="text-sm font-semibold mb-3">Open Reliability Incident</h2>
          <form onSubmit={handleCreate} className="grid gap-3 md:grid-cols-3">
            <select
              value={serviceId}
              onChange={(e) => setServiceId(Number(e.target.value))}
              className="rounded-xl border border-white/15 bg-navy-900 px-3 py-2 text-xs text-white"
            >
              {services.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </select>
            <input
              required
              placeholder="Incident Title (e.g., Latency spike on Lab API Gateway)"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="rounded-xl border border-white/15 bg-navy-900 px-3 py-2 text-xs text-white"
            />
            <select
              value={severity}
              onChange={(e) => setSeverity(e.target.value as "low" | "medium" | "high" | "critical")}
              className="rounded-xl border border-white/15 bg-navy-900 px-3 py-2 text-xs text-white"
            >
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
              <option value="critical">Critical</option>
            </select>
            <textarea
              placeholder="Observed symptoms..."
              value={summary}
              onChange={(e) => setSummary(e.target.value)}
              className="md:col-span-3 rounded-xl border border-white/15 bg-navy-900 px-3 py-2 text-xs text-white"
            />
            <div className="md:col-span-3 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowCreate(false)}
                className="rounded-xl border border-white/15 px-4 py-2 text-xs"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="rounded-xl bg-electric-600 px-4 py-2 text-xs font-semibold text-white"
              >
                Create Incident
              </button>
            </div>
          </form>
        </LiquidGlassCard>
      )}

      {incidents.length === 0 ? (
        <EmptyState
          title="No incidents recorded"
          description="Open an incident manually or run a controlled failure simulation to investigate with our 6-agent AI pipeline."
        />
      ) : (
        <div className="space-y-4">
          {incidents
            .filter((inc) => (!severityFilter || inc.severity === severityFilter))
            .filter((inc) =>
              !searchQuery.trim()
                ? true
                : `${inc.title} ${inc.summary} ${inc.probable_root_cause}`
                    .toLowerCase()
                    .includes(searchQuery.trim().toLowerCase())
            )
            .map((inc) => (
            <LiquidGlassCard key={inc.id} className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-2.5">
                  <span className="text-xs text-slate-400">#{inc.id}</span>
                  <h3 className="text-base font-bold">{inc.title}</h3>
                  <StatusBadge value={inc.severity} />
                  <StatusBadge value={inc.status} />
                  {inc.is_simulation_related && (
                    <span className="rounded bg-purple-500/20 px-2 py-0.5 text-[10px] font-medium text-purple-300">
                      SIMULATION
                    </span>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  <Link
                    href={`/investigations?incidentId=${inc.id}`}
                    className="rounded-xl border border-white/15 bg-white/5 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-white/10"
                  >
                    Workspace
                  </Link>
                  {user?.role !== "viewer" && (
                    <button
                      onClick={() => void handleInvestigate(inc.id)}
                      disabled={busyId === inc.id}
                      className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-electric-600 to-aurora-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:opacity-95 disabled:opacity-50"
                    >
                      <Bot className="h-3.5 w-3.5" />
                      {busyId === inc.id ? "Investigating..." : "Run 6-Agent Investigation"}
                    </button>
                  )}
                  {inc.status !== "resolved" && user?.role !== "viewer" && (
                    <button
                      onClick={() => void handleResolve(inc.id)}
                      disabled={busyId === inc.id}
                      className="inline-flex items-center gap-1 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-3 py-1.5 text-xs font-medium text-emerald-300 hover:bg-emerald-500/20"
                    >
                      <CheckCircle className="h-3.5 w-3.5" />
                      Resolve
                    </button>
                  )}
                </div>
              </div>
              <p className="text-xs text-slate-300">{inc.summary}</p>
              {inc.probable_root_cause && (
                <div className="rounded-xl border border-white/10 bg-white/5 p-3 text-xs space-y-1">
                  <div>
                    <span className="font-semibold text-cyber-400">Probable Root Cause: </span>
                    {inc.probable_root_cause}
                  </div>
                  <div>
                    <span className="font-semibold text-emerald-400">Recommended Action: </span>
                    {inc.recommended_action}
                  </div>
                  <div className="text-[11px] text-slate-400">
                    Investigation Mode: {inc.investigation_mode}
                  </div>
                </div>
              )}
            </LiquidGlassCard>
          ))}
        </div>
      )}
    </div>
  );
}
