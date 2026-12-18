"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Check, Play, Plus, ShieldCheck, X } from "lucide-react";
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

interface ServiceItem {
  id: number;
  name: string;
  slug: string;
  recovery_allowed: boolean;
}

interface Approval {
  id: number;
  service_id: number;
  target_service_slug: string;
  action_type: string;
  reason: string;
  rollback_plan: string;
  status: string;
  decision_comment: string;
  created_at: string;
}

interface RecoveryAction {
  id: number;
  approval_id: number;
  action_type: string;
  status: string;
  verification_passed: boolean;
  pre_check: Record<string, number | boolean | string | null>;
  post_check: Record<string, number | boolean | string | null>;
  details: string;
  executed_at: string;
}

export default function RecoveryCenterPage() {
  const { activeProject, user } = useAuth();
  const [services, setServices] = useState<ServiceItem[]>([]);
  const [approvals, setApprovals] = useState<Approval[]>([]);
  const [actions, setActions] = useState<RecoveryAction[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [serviceId, setServiceId] = useState<number>(0);
  const [actionType, setActionType] = useState<
    "disable_simulated_fault" | "reset_lab_service" | "rerun_health_check" | "recommend_rollback"
  >("disable_simulated_fault");
  const [reason, setReason] = useState("");
  const [rollbackPlan, setRollbackPlan] = useState(
    "Re-verify telemetry and re-apply prior configuration snapshot if health checks degrade."
  );

  const loadData = useCallback(async () => {
    if (!activeProject) return;
    try {
      setError(null);
      const [svcList, apList, actList] = await Promise.all([
        apiFetch<ServiceItem[]>(`/api/v1/projects/${activeProject.id}/services`),
        apiFetch<Approval[]>(`/api/v1/recovery/projects/${activeProject.id}/approvals`),
        apiFetch<RecoveryAction[]>(`/api/v1/recovery/projects/${activeProject.id}/actions`),
      ]);
      setServices(svcList);
      if (!serviceId && svcList.length > 0) setServiceId(svcList[0].id);
      setApprovals(apList);
      setActions(actList);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load recovery center");
    } finally {
      setLoading(false);
    }
  }, [activeProject, serviceId]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handlePropose = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeProject) return;
    setError(null);
    try {
      await apiFetch(`/api/v1/recovery/projects/${activeProject.id}/propose`, {
        method: "POST",
        body: JSON.stringify({
          service_id: serviceId,
          action_type: actionType,
          reason,
          rollback_plan: rollbackPlan,
        }),
      });
      setReason("");
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Proposal failed");
    }
  };

  const handleDecide = async (id: number, decision: "approved" | "rejected") => {
    setBusyId(id);
    setError(null);
    try {
      await apiFetch(`/api/v1/recovery/approvals/${id}/decide`, {
        method: "POST",
        body: JSON.stringify({
          decision,
          comment: decision === "approved" ? "Approved by SRE operator" : "Rejected by operator",
        }),
      });
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Decision failed");
    } finally {
      setBusyId(null);
    }
  };

  const handleExecute = async (id: number) => {
    setBusyId(id);
    setError(null);
    try {
      await apiFetch(`/api/v1/recovery/approvals/${id}/execute`, { method: "POST" });
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Execution failed");
    } finally {
      setBusyId(null);
    }
  };

  if (loading) return <SkeletonCard lines={6} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <ShieldCheck className="h-6 w-6 text-emerald-400" />
          Human-Approved Recovery Center
        </h1>
        <p className="text-sm text-slate-400">
          Allowlisted remediation workflows with mandatory human approval, cooldown checks, audit trail, and post-action verification.
        </p>
      </div>

      {error && <ErrorBanner message={error} onRetry={loadData} />}

      {user?.role !== "viewer" && (
        <LiquidGlassCard>
          <h2 className="text-sm font-semibold flex items-center gap-2 mb-3">
            <Plus className="h-4 w-4 text-cyber-400" />
            Propose Safe Recovery Action
          </h2>
          <form onSubmit={handlePropose} className="grid gap-3 md:grid-cols-2">
            <select
              value={serviceId}
              onChange={(e) => setServiceId(Number(e.target.value))}
              className="rounded-xl border border-white/15 bg-navy-900 px-3 py-2 text-xs text-white"
            >
              {services.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name} ({s.recovery_allowed ? "Lab Remediation Allowed" : "Health Check / Rollback Note Only"})
                </option>
              ))}
            </select>

            <select
              value={actionType}
              onChange={(e) =>
                setActionType(
                  e.target.value as
                    | "disable_simulated_fault"
                    | "reset_lab_service"
                    | "rerun_health_check"
                    | "recommend_rollback"
                )
              }
              className="rounded-xl border border-white/15 bg-navy-900 px-3 py-2 text-xs text-white"
            >
              <option value="disable_simulated_fault">Disable Active Simulated Fault</option>
              <option value="reset_lab_service">Reset Lab Service Config</option>
              <option value="rerun_health_check">Re-run Health Checks</option>
              <option value="recommend_rollback">Record Rollback Procedure</option>
            </select>

            <input
              required
              minLength={5}
              placeholder="Reason for remediation (min 5 chars)"
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              className="rounded-xl border border-white/15 bg-navy-900 px-3 py-2 text-xs text-white"
            />
            <input
              required
              minLength={5}
              placeholder="Rollback plan"
              value={rollbackPlan}
              onChange={(e) => setRollbackPlan(e.target.value)}
              className="rounded-xl border border-white/15 bg-navy-900 px-3 py-2 text-xs text-white"
            />

            <div className="md:col-span-2 flex justify-end">
              <button
                type="submit"
                className="rounded-xl bg-electric-600 px-5 py-2 text-xs font-semibold text-white hover:bg-electric-500"
              >
                Submit for Approval
              </button>
            </div>
          </form>
        </LiquidGlassCard>
      )}

      {/* Approval Queue */}
      <LiquidGlassCard className="space-y-3">
        <h2 className="text-sm font-semibold">Approval Queue</h2>
        {approvals.length === 0 ? (
          <EmptyState
            title="No recovery proposals"
            description="Propose a safe remediation action above or from the AI Investigation Workspace."
          />
        ) : (
          <div className="space-y-3">
            {approvals.map((ap) => (
              <div
                key={ap.id}
                className="rounded-xl border border-white/10 bg-white/5 p-4 flex flex-wrap items-center justify-between gap-4"
              >
                <div className="space-y-1 text-xs max-w-2xl">
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-sm">
                      #{ap.id} • {ap.action_type}
                    </span>
                    <StatusBadge value={ap.status} />
                    <span className="text-cyber-400">{ap.target_service_slug}</span>
                  </div>
                  <p className="text-slate-300">Reason: {ap.reason}</p>
                  <p className="text-slate-400">Rollback Plan: {ap.rollback_plan}</p>
                </div>

                {user?.role !== "viewer" && (
                  <div className="flex items-center gap-2">
                    {ap.status === "pending" && (
                      <>
                        <button
                          onClick={() => void handleDecide(ap.id, "approved")}
                          disabled={busyId === ap.id}
                          className="inline-flex items-center gap-1 rounded-xl bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-500"
                        >
                          <Check className="h-3.5 w-3.5" /> Approve
                        </button>
                        <button
                          onClick={() => void handleDecide(ap.id, "rejected")}
                          disabled={busyId === ap.id}
                          className="inline-flex items-center gap-1 rounded-xl border border-rose-500/40 px-3 py-1.5 text-xs text-rose-300 hover:bg-rose-500/15"
                        >
                          <X className="h-3.5 w-3.5" /> Reject
                        </button>
                      </>
                    )}
                    {ap.status === "approved" && (
                      <button
                        onClick={() => void handleExecute(ap.id)}
                        disabled={busyId === ap.id}
                        className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-electric-600 to-cyan-600 px-4 py-2 text-xs font-semibold text-white hover:opacity-95"
                      >
                        <Play className="h-3.5 w-3.5" />
                        {busyId === ap.id ? "Executing..." : "Execute & Verify"}
                      </button>
                    )}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </LiquidGlassCard>

      {/* Executed Actions & Post-Action Verification */}
      <LiquidGlassCard className="space-y-3">
        <h2 className="text-sm font-semibold">Executed Recovery Audit & Verification</h2>
        {actions.length === 0 ? (
          <p className="text-xs text-slate-400">No recovery actions executed yet.</p>
        ) : (
          <div className="space-y-3">
            {actions.map((act) => (
              <div key={act.id} className="rounded-xl border border-white/10 bg-white/5 p-4 text-xs space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="font-bold">{act.action_type}</span>
                    <StatusBadge value={act.verification_passed ? "completed" : "degraded"} />
                  </div>
                  <span className="text-slate-400">
                    {new Date(act.executed_at).toLocaleString()}
                  </span>
                </div>
                <p className="text-slate-300">{act.details}</p>
                <div className="grid gap-3 md:grid-cols-2">
                  <div className="rounded-lg bg-navy-950/60 p-2.5">
                    <div className="text-slate-400 font-semibold">Pre-Check</div>
                    <div>
                      Up: {String(act.pre_check.is_up)} • Latency:{" "}
                      {formatMetric(act.pre_check.latency_ms as number | null, " ms")} • Errors:{" "}
                      {formatMetric(act.pre_check.error_rate_pct as number | null, "%")}
                    </div>
                  </div>
                  <div className="rounded-lg bg-navy-950/60 p-2.5">
                    <div className="text-emerald-400 font-semibold">Post-Check Verification</div>
                    <div>
                      Up: {String(act.post_check.is_up)} • Latency:{" "}
                      {formatMetric(act.post_check.latency_ms as number | null, " ms")} • Errors:{" "}
                      {formatMetric(act.post_check.error_rate_pct as number | null, "%")}
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </LiquidGlassCard>
    </div>
  );
}
