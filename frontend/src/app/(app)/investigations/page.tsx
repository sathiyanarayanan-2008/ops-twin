"use client";

import React, { Suspense, useCallback, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Bot, Info, Play, ShieldCheck } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import {
  EmptyState,
  ErrorBanner,
  LiquidGlassCard,
  SkeletonCard,
  StatusBadge,
} from "@/components/ui/Primitives";

interface IncidentSummary {
  id: number;
  service_id: number;
  title: string;
  severity: string;
  status: string;
  investigation_mode: string;
}

interface AgentOutput {
  agent_name: string;
  incident_summary: string;
  supporting_evidence: string[];
  probable_root_cause: string;
  alternative_explanations: string[];
  affected_services: string[];
  confidence: number;
  uncertainty_notes: string;
  recommended_action: string;
  verification_criteria: string[];
  details: Record<string, unknown>;
}

interface AgentRun {
  id: number;
  agent_name: string;
  execution_mode: string;
  model_used: string;
  status: string;
  duration_ms: number;
  confidence: number;
  output_json: AgentOutput;
  created_at: string;
}

function InvestigationWorkspaceInner() {
  const router = useRouter();
  const params = useSearchParams();
  const initialId = params.get("incidentId");

  const { activeProject, user } = useAuth();
  const [incidents, setIncidents] = useState<IncidentSummary[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(
    initialId ? Number(initialId) : null
  );
  const [detail, setDetail] = useState<{
    incident: IncidentSummary;
    agent_runs: AgentRun[];
  } | null>(null);
  const [aiConfigured, setAiConfigured] = useState<boolean>(false);
  const [running, setRunning] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadWorkspace = useCallback(async () => {
    if (!activeProject) return;
    try {
      setError(null);
      const [incList, cfg] = await Promise.all([
        apiFetch<IncidentSummary[]>(`/api/v1/incidents/projects/${activeProject.id}`),
        apiFetch<{ ai_configured: boolean }>(`/api/v1/settings/config`),
      ]);
      setIncidents(incList);
      setAiConfigured(cfg.ai_configured);

      const targetId =
        selectedId && incList.some((i) => i.id === selectedId)
          ? selectedId
          : incList[0]?.id ?? null;

      if (targetId) {
        setSelectedId(targetId);
        const det = await apiFetch<{ incident: IncidentSummary; agent_runs: AgentRun[] }>(
          `/api/v1/incidents/${targetId}`
        );
        setDetail(det);
      } else {
        setDetail(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load investigation workspace");
    } finally {
      setLoading(false);
    }
  }, [activeProject, selectedId]);

  useEffect(() => {
    void loadWorkspace();
  }, [loadWorkspace]);

  const handleRunAgents = async () => {
    if (!selectedId) return;
    setRunning(true);
    setError(null);
    try {
      await apiFetch(`/api/v1/incidents/${selectedId}/investigate?force=true`, { method: "POST" });
      await loadWorkspace();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Agent investigation failed");
    } finally {
      setRunning(false);
    }
  };

  const handleProposeRecovery = async () => {
    if (!activeProject || !detail) return;
    try {
      const recoveryRun = detail.agent_runs.find((r) => r.agent_name === "Recovery Agent");
      const allowedAction =
        (recoveryRun?.output_json?.details?.allowlisted_action as string) ||
        "disable_simulated_fault";
      await apiFetch(`/api/v1/recovery/projects/${activeProject.id}/propose`, {
        method: "POST",
        body: JSON.stringify({
          service_id: detail.incident.service_id,
          incident_id: detail.incident.id,
          action_type: allowedAction,
          reason: `Proposed by Recovery Agent for Incident #${detail.incident.id}: ${detail.incident.title}`,
          rollback_plan: "Re-inspect telemetry and re-run health checks if metrics degrade after execution.",
        }),
      });
      router.push("/recovery");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not propose recovery");
    }
  };

  if (loading) return <SkeletonCard lines={8} />;

  // Show the latest run per agent name so repeated investigations display cleanly
  const latestByAgent = new Map<string, AgentRun>();
  (detail?.agent_runs || []).forEach((r) => latestByAgent.set(r.agent_name, r));
  const agentCards = Array.from(latestByAgent.values());

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Bot className="h-6 w-6 text-cyber-400" />
            Multi-Agent AI Investigation Workspace
          </h1>
          <p className="text-sm text-slate-400">
            6 specialized agents: Observer, Detective, Impact, Recovery, FinOps, and Verification.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Select incident"
            value={selectedId ?? ""}
            onChange={(e) => setSelectedId(Number(e.target.value))}
            className="rounded-xl border border-white/15 bg-navy-900 px-3 py-2 text-xs text-white"
          >
            {incidents.map((i) => (
              <option key={i.id} value={i.id}>
                #{i.id} — {i.title}
              </option>
            ))}
          </select>

          {selectedId && user?.role !== "viewer" && (
            <button
              onClick={handleRunAgents}
              disabled={running}
              className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-electric-600 to-aurora-600 px-4 py-2 text-xs font-semibold text-white hover:opacity-95 disabled:opacity-50"
            >
              <Play className="h-3.5 w-3.5" />
              {running ? "Running 6 Agents..." : "Execute 6-Agent Pipeline"}
            </button>
          )}
        </div>
      </div>

      {!aiConfigured && (
        <div className="flex items-start gap-3 rounded-xl border border-amber-500/35 bg-amber-500/10 px-4 py-3 text-xs text-amber-200">
          <Info className="h-4 w-4 shrink-0 text-amber-400 mt-0.5" />
          <div>
            <strong>Deterministic Rule-Based Diagnostics Mode:</strong> No external LLM API key
            (<code className="text-amber-300">GEMINI_API_KEY</code> or{" "}
            <code className="text-amber-300">OPENAI_API_KEY</code>) is configured. Investigations run
            using our explicitly labeled deterministic rule-based engine over real measured telemetry—never
            pretending to be LLM-generated.
          </div>
        </div>
      )}

      {error && <ErrorBanner message={error} onRetry={loadWorkspace} />}

      {!detail ? (
        <EmptyState
          title="No incidents selected"
          description="Create an incident on the Incidents page or run a Simulation / Benchmark first."
        />
      ) : agentCards.length === 0 ? (
        <EmptyState
          title="Investigation not executed yet"
          description="Click 'Execute 6-Agent Pipeline' to run Observer, Detective, Impact, Recovery, FinOps, and Verification agents."
        />
      ) : (
        <>
          <div className="flex flex-wrap items-center justify-between gap-3 liquid-glass rounded-2xl p-4">
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <span className="text-sm font-bold">{detail.incident.title}</span>
                <StatusBadge value={detail.incident.status} />
                <StatusBadge value={detail.incident.investigation_mode} />
              </div>
              <div className="text-xs text-slate-400">
                All agent outputs are schema-validated and grounded in real database telemetry snapshots.
              </div>
            </div>
            {user?.role !== "viewer" && (
              <button
                onClick={handleProposeRecovery}
                className="inline-flex items-center gap-1.5 rounded-xl border border-emerald-500/40 bg-emerald-500/15 px-4 py-2 text-xs font-semibold text-emerald-300 hover:bg-emerald-500/25"
              >
                <ShieldCheck className="h-4 w-4" />
                Propose Recommended Recovery
              </button>
            )}
          </div>

          <div className="grid gap-5 md:grid-cols-2">
            {agentCards.map((run) => {
              const out = run.output_json;
              return (
                <LiquidGlassCard key={run.id} className="space-y-3">
                  <div className="flex items-center justify-between gap-2 border-b border-white/10 pb-2.5">
                    <div>
                      <h3 className="text-sm font-bold text-white">{run.agent_name}</h3>
                      <div className="text-[11px] text-slate-400">
                        Mode: <span className="text-cyber-400">{run.execution_mode}</span> • Model:{" "}
                        {run.model_used} • {run.duration_ms.toFixed(1)} ms
                      </div>
                    </div>
                    <span className="rounded-lg bg-electric-500/20 px-2.5 py-1 text-xs font-semibold text-electric-300">
                      Confidence {(run.confidence * 100).toFixed(0)}%
                    </span>
                  </div>

                  <p className="text-xs font-medium text-slate-200">{out.incident_summary}</p>

                  <div className="space-y-1.5 text-xs">
                    <div>
                      <span className="font-semibold text-cyber-400">Probable Root Cause: </span>
                      <span className="text-slate-300">{out.probable_root_cause}</span>
                    </div>
                    <div>
                      <span className="font-semibold text-emerald-400">Recommended Action: </span>
                      <span className="text-slate-300">{out.recommended_action}</span>
                    </div>
                    <div>
                      <span className="font-semibold text-purple-300">Affected Services: </span>
                      <span className="text-slate-300">{out.affected_services.join(", ")}</span>
                    </div>
                  </div>

                  <div className="rounded-xl bg-white/5 p-3 text-[11px] space-y-1">
                    <div className="font-semibold text-slate-300">Supporting Evidence</div>
                    <ul className="list-disc pl-4 space-y-0.5 text-slate-400">
                      {out.supporting_evidence.map((ev, idx) => (
                        <li key={idx}>{ev}</li>
                      ))}
                    </ul>
                  </div>

                  <div className="rounded-xl bg-white/5 p-3 text-[11px] space-y-1">
                    <div className="font-semibold text-slate-300">Verification Criteria</div>
                    <ul className="list-disc pl-4 space-y-0.5 text-slate-400">
                      {out.verification_criteria.map((vc, idx) => (
                        <li key={idx}>{vc}</li>
                      ))}
                    </ul>
                  </div>

                  <div className="text-[11px] text-amber-300/90">
                    Uncertainty: {out.uncertainty_notes}
                  </div>
                </LiquidGlassCard>
              );
            })}
          </div>
        </>
      )}
    </div>
  );
}

export default function InvestigationsPage() {
  return (
    <Suspense fallback={<SkeletonCard lines={8} />}>
      <InvestigationWorkspaceInner />
    </Suspense>
  );
}
