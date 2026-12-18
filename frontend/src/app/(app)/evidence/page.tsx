"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Download, FileCheck2, Play, Printer } from "lucide-react";
import { apiFetch, downloadWithAuth } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import {
  EmptyState,
  ErrorBanner,
  formatMetric,
  LiquidGlassCard,
  SkeletonCard,
  StatusBadge,
} from "@/components/ui/Primitives";

interface EvidenceRepo {
  generated_at: string;
  counts: Record<string, number>;
  incidents: Array<{
    id: number;
    service: string;
    title: string;
    severity: string;
    status: string;
    investigation_mode: string;
    probable_root_cause: string;
    opened_at: string;
  }>;
  recovery_actions: Array<{
    id: number;
    service: string;
    action_type: string;
    verification_passed: boolean;
    details: string;
    executed_at: string;
  }>;
  benchmarks: Array<{
    id: number;
    title: string;
    methodology: string;
    sample_size: number;
    baseline_metrics: Record<string, number | string | null>;
    degraded_metrics: Record<string, number | string | null>;
    recovered_metrics: Record<string, number | string | null>;
    comparison: Record<string, number | null>;
    completed_at: string | null;
  }>;
  deployments: Array<{
    id: number;
    version: string;
    environment: string;
    platform: string;
    status: string;
    notes: string;
    deployed_at: string;
  }>;
}

export default function EvidenceCenterPage() {
  const { activeProject, user } = useAuth();
  const [repo, setRepo] = useState<EvidenceRepo | null>(null);
  const [faultType, setFaultType] = useState<"latency_delay" | "http_503">("latency_delay");
  const [loading, setLoading] = useState(true);
  const [runningBench, setRunningBench] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadEvidence = useCallback(async () => {
    if (!activeProject) return;
    try {
      setError(null);
      const data = await apiFetch<EvidenceRepo>(`/api/v1/evidence/projects/${activeProject.id}`);
      setRepo(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load evidence repository");
    } finally {
      setLoading(false);
    }
  }, [activeProject]);

  useEffect(() => {
    void loadEvidence();
  }, [loadEvidence]);

  const handleRunBenchmark = async () => {
    if (!activeProject) return;
    setRunningBench(true);
    setError(null);
    try {
      await apiFetch(
        `/api/v1/evidence/projects/${activeProject.id}/benchmark?fault_type=${faultType}`,
        { method: "POST" }
      );
      await loadEvidence();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Benchmark execution failed");
    } finally {
      setRunningBench(false);
    }
  };

  if (loading) return <SkeletonCard lines={7} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <FileCheck2 className="h-6 w-6 text-cyber-400" />
            Operational Evidence Center
          </h1>
          <p className="text-sm text-slate-400">
            Auditable incident timelines, 6-agent outputs, recovery logs, deployments, and repeatable benchmarks.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 no-print">
          {user?.role !== "viewer" && (
            <>
              <select
                aria-label="Benchmark fault type"
                value={faultType}
                onChange={(e) => setFaultType(e.target.value as "latency_delay" | "http_503")}
                className="rounded-xl border border-white/15 bg-navy-900 px-3 py-2 text-xs text-white"
              >
                <option value="latency_delay">Latency Delay Fault</option>
                <option value="http_503">HTTP 503 Fault</option>
              </select>
              <button
                onClick={handleRunBenchmark}
                disabled={runningBench}
                className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-electric-600 to-aurora-600 px-4 py-2 text-xs font-semibold text-white hover:opacity-95 disabled:opacity-50"
              >
                <Play className="h-3.5 w-3.5" />
                {runningBench ? "Running Controlled Benchmark..." : "Run 7-Step Benchmark"}
              </button>
            </>
          )}
          {activeProject && (
            <>
              <button
                onClick={() =>
                  void downloadWithAuth(
                    `/api/v1/evidence/projects/${activeProject.id}/export/json`,
                    `opstwin-evidence-${activeProject.id}.json`
                  )
                }
                className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-white/5 px-3 py-2 text-xs font-semibold hover:bg-white/10"
              >
                <Download className="h-3.5 w-3.5 text-cyber-400" />
                Export JSON
              </button>
              <button
                onClick={() =>
                  void downloadWithAuth(
                    `/api/v1/evidence/projects/${activeProject.id}/export/csv`,
                    `opstwin-evidence-${activeProject.id}.csv`
                  )
                }
                className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-white/5 px-3 py-2 text-xs font-semibold hover:bg-white/10"
              >
                <Download className="h-3.5 w-3.5 text-emerald-400" />
                Export CSV
              </button>
              <button
                onClick={() => window.print()}
                className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-white/5 px-3 py-2 text-xs font-semibold hover:bg-white/10"
              >
                <Printer className="h-3.5 w-3.5" />
                Print Report
              </button>
            </>
          )}
        </div>
      </div>

      {error && <ErrorBanner message={error} onRetry={loadEvidence} />}

      {repo && (
        <>
          <div className="grid gap-4 grid-cols-2 sm:grid-cols-4">
            <LiquidGlassCard>
              <div className="text-xs text-slate-400">Telemetry Samples</div>
              <div className="mt-1 text-2xl font-bold">{repo.counts.metric_samples}</div>
            </LiquidGlassCard>
            <LiquidGlassCard>
              <div className="text-xs text-slate-400">Agent Runs</div>
              <div className="mt-1 text-2xl font-bold">{repo.counts.agent_runs}</div>
            </LiquidGlassCard>
            <LiquidGlassCard>
              <div className="text-xs text-slate-400">Recovery Actions</div>
              <div className="mt-1 text-2xl font-bold">{repo.counts.recovery_actions}</div>
            </LiquidGlassCard>
            <LiquidGlassCard>
              <div className="text-xs text-slate-400">Benchmarks</div>
              <div className="mt-1 text-2xl font-bold">{repo.counts.benchmarks}</div>
            </LiquidGlassCard>
          </div>

          <LiquidGlassCard className="space-y-3">
            <h2 className="text-sm font-semibold">Controlled Benchmark Runs</h2>
            {repo.benchmarks.length === 0 ? (
              <EmptyState
                title="No benchmark results recorded"
                description="Click 'Run 7-Step Benchmark' (with lab services running) to capture real baseline, fault, and recovery metrics."
              />
            ) : (
              <div className="space-y-3">
                {repo.benchmarks.map((b) => (
                  <div key={b.id} className="rounded-xl border border-white/10 bg-white/5 p-4 text-xs space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="text-sm font-bold">{b.title}</span>
                      <span className="text-cyber-400">Sample Size: n={b.sample_size}</span>
                    </div>
                    <p className="text-slate-400">Methodology: {b.methodology}</p>
                    <div className="grid gap-3 md:grid-cols-3 pt-2">
                      <div className="rounded-lg bg-navy-950/60 p-3">
                        <div className="font-semibold text-slate-300">Baseline</div>
                        <div>
                          Avg Latency: {formatMetric(b.baseline_metrics.avg_latency_ms as number | null, " ms")}
                        </div>
                        <div>
                          Availability: {formatMetric(b.baseline_metrics.availability_pct as number | null, "%")}
                        </div>
                      </div>
                      <div className="rounded-lg bg-navy-950/60 p-3">
                        <div className="font-semibold text-rose-400">During Fault</div>
                        <div>
                          Avg Latency: {formatMetric(b.degraded_metrics.avg_latency_ms as number | null, " ms")}
                        </div>
                        <div>
                          Availability: {formatMetric(b.degraded_metrics.availability_pct as number | null, "%")}
                        </div>
                      </div>
                      <div className="rounded-lg bg-navy-950/60 p-3">
                        <div className="font-semibold text-emerald-400">Post-Recovery</div>
                        <div>
                          Avg Latency: {formatMetric(b.recovered_metrics.avg_latency_ms as number | null, " ms")}
                        </div>
                        <div>
                          Recovery Improvement:{" "}
                          {formatMetric(b.comparison.latency_reduction_from_degraded_pct, "%")}
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </LiquidGlassCard>

          <div className="grid gap-5 md:grid-cols-2">
            <LiquidGlassCard className="space-y-3">
              <h2 className="text-sm font-semibold">Incident Evidence Log</h2>
              {repo.incidents.length === 0 ? (
                <p className="text-xs text-slate-400">No incidents recorded yet.</p>
              ) : (
                <div className="space-y-2 max-h-72 overflow-y-auto text-xs">
                  {repo.incidents.map((inc) => (
                    <div key={inc.id} className="rounded-xl border border-white/10 bg-white/5 p-3">
                      <div className="flex items-center justify-between">
                        <span className="font-semibold">
                          #{inc.id} {inc.title}
                        </span>
                        <StatusBadge value={inc.status} />
                      </div>
                      <div className="text-slate-400 mt-1">
                        {inc.service} • {inc.investigation_mode}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </LiquidGlassCard>

            <LiquidGlassCard className="space-y-3">
              <h2 className="text-sm font-semibold">Deployment Records</h2>
              <div className="space-y-2 max-h-72 overflow-y-auto text-xs">
                {repo.deployments.map((d) => (
                  <div key={d.id} className="rounded-xl border border-white/10 bg-white/5 p-3">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold">
                        {d.version} ({d.platform})
                      </span>
                      <StatusBadge value={d.status} />
                    </div>
                    <div className="text-slate-400 mt-1">{d.notes}</div>
                  </div>
                ))}
              </div>
            </LiquidGlassCard>
          </div>
        </>
      )}
    </div>
  );
}
