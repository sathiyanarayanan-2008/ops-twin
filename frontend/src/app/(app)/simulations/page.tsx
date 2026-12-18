"use client";

import React, { useCallback, useEffect, useState } from "react";
import { FlaskConical, Play, ShieldAlert, Square } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import {
  EmptyState,
  ErrorBanner,
  formatMetric,
  LiquidGlassCard,
  SkeletonCard,
  StatusBadge,
} from "@/components/ui/Primitives";

interface Scenario {
  fault_type: "latency_delay" | "http_503" | "unavailable" | "cpu_pressure";
  label: string;
  description: string;
  default_duration_seconds: number;
}

interface ServiceItem {
  id: number;
  name: string;
  slug: string;
  is_lab_service: boolean;
  simulation_allowed: boolean;
}

interface SimulationRun {
  id: number;
  service_id: number;
  fault_type: string;
  intensity: number;
  duration_seconds: number;
  status: string;
  started_at: string;
  expires_at: string;
  ended_at: string | null;
  baseline_snapshot_json: Record<string, number | boolean | string | null>;
  during_snapshot_json: Record<string, number | boolean | string | null>;
  post_recovery_snapshot_json: Record<string, number | boolean | string | null>;
  notes: string;
}

export default function SimulationsPage() {
  const { activeProject, user } = useAuth();
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [services, setServices] = useState<ServiceItem[]>([]);
  const [runs, setRuns] = useState<SimulationRun[]>([]);

  const [targetId, setTargetId] = useState<number>(0);
  const [faultType, setFaultType] = useState<Scenario["fault_type"]>("latency_delay");
  const [intensity, setIntensity] = useState<number>(1.5);
  const [duration, setDuration] = useState<number>(45);
  const [notes, setNotes] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadLab = useCallback(async () => {
    if (!activeProject) return;
    try {
      setError(null);
      const [scen, svcList, simRuns] = await Promise.all([
        apiFetch<Scenario[]>("/api/v1/simulations/scenarios"),
        apiFetch<ServiceItem[]>(`/api/v1/projects/${activeProject.id}/services`),
        apiFetch<SimulationRun[]>(`/api/v1/simulations/projects/${activeProject.id}`),
      ]);
      setScenarios(scen);
      const labSvcs = svcList.filter((s) => s.is_lab_service && s.simulation_allowed);
      setServices(labSvcs);
      if (!targetId && labSvcs.length > 0) setTargetId(labSvcs[0].id);
      setRuns(simRuns);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load simulation lab");
    } finally {
      setLoading(false);
    }
  }, [activeProject, targetId]);

  useEffect(() => {
    void loadLab();
  }, [loadLab]);

  const handleStart = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeProject || !targetId) return;
    setBusy(true);
    setError(null);
    try {
      await apiFetch(`/api/v1/simulations/projects/${activeProject.id}/start`, {
        method: "POST",
        body: JSON.stringify({
          service_id: targetId,
          fault_type: faultType,
          intensity: Number(intensity),
          duration_seconds: Number(duration),
          notes,
        }),
      });
      setNotes("");
      await loadLab();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start simulation");
    } finally {
      setBusy(false);
    }
  };

  const handleStop = async (simId: number) => {
    setBusy(true);
    try {
      await apiFetch(`/api/v1/simulations/${simId}/stop`, { method: "POST" });
      await loadLab();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not stop simulation");
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <SkeletonCard lines={6} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <FlaskConical className="h-6 w-6 text-purple-400" />
          Controlled Failure Simulation Lab
        </h1>
        <p className="text-sm text-slate-400">
          Bounded chaos engineering strictly restricted to isolated allowlisted lab microservices.
        </p>
      </div>

      <div className="flex items-start gap-3 rounded-xl border border-purple-500/35 bg-purple-500/10 px-4 py-3 text-xs text-purple-200">
        <ShieldAlert className="h-4 w-4 shrink-0 text-purple-400 mt-0.5" />
        <div>
          <strong>Safety Boundary Enforced:</strong> Failure injection cannot target external URLs or
          non-lab services. Every fault has a bounded max duration (180s), manual cancellation, and
          automatic expiration cleanup.
        </div>
      </div>

      {error && <ErrorBanner message={error} onRetry={loadLab} />}

      {/* Launch Controlled Simulation */}
      <LiquidGlassCard>
        <h2 className="text-sm font-semibold mb-4">Configure & Launch Bounded Fault</h2>
        <form onSubmit={handleStart} className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          <div>
            <label className="block text-xs text-slate-400 mb-1">Target Lab Service</label>
            <select
              value={targetId}
              onChange={(e) => setTargetId(Number(e.target.value))}
              className="w-full rounded-xl border border-white/15 bg-navy-900 px-3 py-2 text-xs text-white"
            >
              {services.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name} ({s.slug})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1">Fault Scenario</label>
            <select
              value={faultType}
              onChange={(e) => setFaultType(e.target.value as Scenario["fault_type"])}
              className="w-full rounded-xl border border-white/15 bg-navy-900 px-3 py-2 text-xs text-white"
            >
              {scenarios.map((sc) => (
                <option key={sc.fault_type} value={sc.fault_type}>
                  {sc.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1">
              Duration ({duration}s, max 180s)
            </label>
            <input
              type="range"
              min={10}
              max={180}
              step={5}
              value={duration}
              onChange={(e) => setDuration(Number(e.target.value))}
              className="w-full accent-purple-400 mt-2"
            />
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1">Intensity ({intensity}x)</label>
            <input
              type="range"
              min={0.5}
              max={4.0}
              step={0.5}
              value={intensity}
              onChange={(e) => setIntensity(Number(e.target.value))}
              className="w-full accent-cyan-400 mt-2"
            />
          </div>

          <div className="md:col-span-2 lg:col-span-3">
            <input
              placeholder="Experiment notes (optional)"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              className="w-full rounded-xl border border-white/15 bg-navy-900 px-3 py-2 text-xs text-white"
            />
          </div>

          {user?.role !== "viewer" && (
            <button
              type="submit"
              disabled={busy || services.length === 0}
              className="inline-flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-purple-600 to-electric-600 px-4 py-2 text-xs font-semibold text-white hover:opacity-95 disabled:opacity-50"
            >
              <Play className="h-3.5 w-3.5" />
              {busy ? "Injecting..." : "Inject Controlled Fault"}
            </button>
          )}
        </form>
      </LiquidGlassCard>

      {/* Simulation History & Snapshots */}
      {runs.length === 0 ? (
        <EmptyState
          title="No simulation runs yet"
          description="Start a bounded fault experiment above to compare Baseline, During-Failure, and Post-Recovery telemetry."
        />
      ) : (
        <div className="space-y-4">
          {runs.map((sim) => (
            <LiquidGlassCard key={sim.id} className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <span className="text-xs text-slate-400">Sim #{sim.id}</span>
                  <span className="text-sm font-bold">{sim.fault_type}</span>
                  <StatusBadge value={sim.status} />
                  <span className="text-xs text-slate-400">
                    Intensity {sim.intensity}x • {sim.duration_seconds}s
                  </span>
                </div>
                {sim.status === "active" && user?.role !== "viewer" && (
                  <button
                    onClick={() => void handleStop(sim.id)}
                    disabled={busy}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-rose-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-rose-500"
                  >
                    <Square className="h-3 w-3" />
                    Stop & Clean Up
                  </button>
                )}
              </div>

              <div className="grid gap-3 md:grid-cols-3 text-xs">
                {[
                  { label: "Baseline (Pre-Fault)", snap: sim.baseline_snapshot_json },
                  { label: "During Failure", snap: sim.during_snapshot_json },
                  { label: "Post-Recovery", snap: sim.post_recovery_snapshot_json },
                ].map((phase) => (
                  <div key={phase.label} className="rounded-xl border border-white/10 bg-white/5 p-3 space-y-1">
                    <div className="font-semibold text-cyber-400">{phase.label}</div>
                    {!phase.snap || Object.keys(phase.snap).length === 0 ? (
                      <div className="text-slate-400">Pending recovery measurement</div>
                    ) : (
                      <>
                        <div>
                          Up: <strong>{String(phase.snap.is_up)}</strong> • HTTP:{" "}
                          {String(phase.snap.http_status ?? "N/A")}
                        </div>
                        <div>
                          Latency:{" "}
                          <strong>
                            {formatMetric(phase.snap.latency_ms as number | null, " ms")}
                          </strong>{" "}
                          • Error:{" "}
                          {formatMetric(phase.snap.error_rate_pct as number | null, "%")}
                        </div>
                        <div className="text-[10px] text-slate-400">
                          {phase.snap.timestamp
                            ? new Date(String(phase.snap.timestamp)).toLocaleTimeString()
                            : ""}
                        </div>
                      </>
                    )}
                  </div>
                ))}
              </div>
            </LiquidGlassCard>
          ))}
        </div>
      )}
    </div>
  );
}
