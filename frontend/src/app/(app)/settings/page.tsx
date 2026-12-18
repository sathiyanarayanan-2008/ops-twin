"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Settings, Shield, Users } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { ErrorBanner, LiquidGlassCard, SkeletonCard, StatusBadge } from "@/components/ui/Primitives";

interface SafeConfig {
  app_name: string;
  environment: string;
  database_dialect: string;
  ai_provider: string;
  ai_configured: boolean;
  ai_model: string;
  lab_allowlist_hosts: string[];
  simulation_max_duration_seconds: number;
  recovery_cooldown_seconds: number;
  anomaly_min_samples: number;
  otel_enabled: boolean;
}

interface AuditItem {
  id: number;
  user_id: number | null;
  action: string;
  resource_type: string;
  resource_id: string;
  outcome: string;
  created_at: string;
}

interface OrgUser {
  id: number;
  email: string;
  full_name: string;
  role: "admin" | "operator" | "viewer";
}

export default function SettingsPage() {
  const { activeProject, user, refreshWorkspace } = useAuth();
  const [config, setConfig] = useState<SafeConfig | null>(null);
  const [audits, setAudits] = useState<AuditItem[]>([]);
  const [orgUsers, setOrgUsers] = useState<OrgUser[]>([]);
  const [cpuRate, setCpuRate] = useState(0.045);
  const [memRate, setMemRate] = useState(0.008);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const loadSettings = useCallback(async () => {
    try {
      setError(null);
      const [cfg, auditList] = await Promise.all([
        apiFetch<SafeConfig>("/api/v1/settings/config"),
        apiFetch<AuditItem[]>("/api/v1/settings/audit-logs"),
      ]);
      setConfig(cfg);
      setAudits(auditList);
      if (activeProject) {
        setCpuRate(activeProject.cpu_hourly_rate_usd);
        setMemRate(activeProject.mem_gb_hourly_rate_usd);
      }
      if (user && (user.role === "admin" || user.role === "operator")) {
        const users = await apiFetch<OrgUser[]>("/api/v1/auth/users");
        setOrgUsers(users);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load settings");
    } finally {
      setLoading(false);
    }
  }, [activeProject, user]);

  useEffect(() => {
    void loadSettings();
  }, [loadSettings]);

  const handleSaveRates = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeProject) return;
    setMsg(null);
    try {
      await apiFetch(`/api/v1/projects/${activeProject.id}/cost-rates`, {
        method: "PATCH",
        body: JSON.stringify({
          cpu_hourly_rate_usd: Number(cpuRate),
          mem_gb_hourly_rate_usd: Number(memRate),
        }),
      });
      await refreshWorkspace();
      setMsg("Estimated unit cost rates updated.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not update rates");
    }
  };

  const handleRoleChange = async (targetUserId: number, role: "admin" | "operator" | "viewer") => {
    try {
      await apiFetch(`/api/v1/auth/users/${targetUserId}/role`, {
        method: "PATCH",
        body: JSON.stringify({ role }),
      });
      setMsg("User role updated.");
      await loadSettings();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Role update failed");
    }
  };

  if (loading) return <SkeletonCard lines={6} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Settings className="h-6 w-6 text-cyber-400" />
          Platform Settings & Security Audit
        </h1>
        <p className="text-sm text-slate-400">
          Environment posture (secrets redacted), cost estimation rates, RBAC management, and audit trail.
        </p>
      </div>

      {error && <ErrorBanner message={error} onRetry={loadSettings} />}
      {msg && (
        <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-300">
          {msg}
        </div>
      )}

      <div className="grid gap-5 md:grid-cols-2">
        <LiquidGlassCard className="space-y-3">
          <h2 className="text-sm font-semibold flex items-center gap-2">
            <Shield className="h-4 w-4 text-emerald-400" />
            Runtime & Security Configuration
          </h2>
          {config && (
            <div className="grid grid-cols-2 gap-2 text-xs">
              <div className="rounded-lg bg-white/5 p-2.5">
                <div className="text-slate-400">Environment</div>
                <div className="font-semibold">{config.environment}</div>
              </div>
              <div className="rounded-lg bg-white/5 p-2.5">
                <div className="text-slate-400">Database Dialect</div>
                <div className="font-semibold">{config.database_dialect}</div>
              </div>
              <div className="rounded-lg bg-white/5 p-2.5">
                <div className="text-slate-400">AI Provider</div>
                <div className="font-semibold">
                  {config.ai_provider} ({config.ai_configured ? "Configured" : "Deterministic Fallback"})
                </div>
              </div>
              <div className="rounded-lg bg-white/5 p-2.5">
                <div className="text-slate-400">Active Diagnostic Engine</div>
                <div className="font-semibold truncate">{config.ai_model}</div>
              </div>
              <div className="rounded-lg bg-white/5 p-2.5 col-span-2">
                <div className="text-slate-400">SSRF Lab Allowlist Hosts</div>
                <div className="font-mono text-[11px] text-cyber-400">
                  {config.lab_allowlist_hosts.join(", ")}
                </div>
              </div>
            </div>
          )}
        </LiquidGlassCard>

        <LiquidGlassCard>
          <h2 className="text-sm font-semibold mb-3">User-Supplied Cost Estimator Rates</h2>
          <form onSubmit={handleSaveRates} className="space-y-3 text-xs">
            <div>
              <label className="block text-slate-400 mb-1">vCPU Hourly Rate (USD)</label>
              <input
                type="number"
                step="0.001"
                value={cpuRate}
                onChange={(e) => setCpuRate(Number(e.target.value))}
                disabled={user?.role === "viewer"}
                className="w-full rounded-xl border border-white/15 bg-navy-900 px-3 py-2 text-white"
              />
            </div>
            <div>
              <label className="block text-slate-400 mb-1">Memory GB Hourly Rate (USD)</label>
              <input
                type="number"
                step="0.001"
                value={memRate}
                onChange={(e) => setMemRate(Number(e.target.value))}
                disabled={user?.role === "viewer"}
                className="w-full rounded-xl border border-white/15 bg-navy-900 px-3 py-2 text-white"
              />
            </div>
            {user?.role !== "viewer" && (
              <button
                type="submit"
                className="rounded-xl bg-electric-600 px-4 py-2 font-semibold text-white hover:bg-electric-500"
              >
                Save Estimator Rates
              </button>
            )}
          </form>
        </LiquidGlassCard>
      </div>

      {orgUsers.length > 0 && (
        <LiquidGlassCard className="space-y-3">
          <h2 className="text-sm font-semibold flex items-center gap-2">
            <Users className="h-4 w-4 text-cyber-400" />
            Organization RBAC Users
          </h2>
          <div className="space-y-2 text-xs">
            {orgUsers.map((u) => (
              <div
                key={u.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-white/10 bg-white/5 px-3 py-2.5"
              >
                <div>
                  <span className="font-semibold">{u.full_name}</span>{" "}
                  <span className="text-slate-400">({u.email})</span>
                </div>
                {user?.role === "admin" ? (
                  <select
                    value={u.role}
                    onChange={(e) =>
                      void handleRoleChange(u.id, e.target.value as "admin" | "operator" | "viewer")
                    }
                    className="rounded-lg border border-white/15 bg-navy-900 px-2.5 py-1 text-xs text-white"
                  >
                    <option value="admin">admin</option>
                    <option value="operator">operator</option>
                    <option value="viewer">viewer</option>
                  </select>
                ) : (
                  <StatusBadge value={u.role} />
                )}
              </div>
            ))}
          </div>
        </LiquidGlassCard>
      )}

      <LiquidGlassCard className="space-y-3">
        <h2 className="text-sm font-semibold">Security & Operations Audit Trail</h2>
        <div className="max-h-72 overflow-y-auto space-y-1.5 text-xs">
          {audits.map((a) => (
            <div
              key={a.id}
              className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-white/5 bg-white/5 px-3 py-2"
            >
              <div>
                <span className="font-mono text-cyber-400">{a.action}</span> •{" "}
                <span>
                  {a.resource_type}:{a.resource_id}
                </span>
              </div>
              <div className="flex items-center gap-2">
                <StatusBadge value={a.outcome} />
                <span className="text-[10px] text-slate-400">
                  {new Date(a.created_at).toLocaleString()}
                </span>
              </div>
            </div>
          ))}
        </div>
      </LiquidGlassCard>
    </div>
  );
}
