"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { motion } from "framer-motion";
import {
  Activity,
  AlertOctagon,
  BarChart3,
  Bell,
  Bot,
  CheckCircle2,
  FileCheck2,
  FlaskConical,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Network,
  Settings,
  ShieldCheck,
  Sun,
  Wifi,
  WifiOff,
  X,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useProjectWebSocket } from "@/lib/ws";
import { useTheme } from "@/components/layout/ThemeProvider";
import { StatusBadge } from "@/components/ui/Primitives";

interface AlertItem {
  id: number;
  title: string;
  severity: string;
  status: string;
  metric_name: string;
  created_at: string;
}

const NAV_ITEMS = [
  { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
  { href: "/twin", label: "Digital Twin", icon: Network },
  { href: "/monitoring", label: "Live Monitoring", icon: Activity },
  { href: "/incidents", label: "Incidents", icon: AlertOctagon },
  { href: "/investigations", label: "AI Investigation", icon: Bot },
  { href: "/simulations", label: "Simulation Lab", icon: FlaskConical },
  { href: "/recovery", label: "Recovery Center", icon: ShieldCheck },
  { href: "/analytics", label: "Cost & Perf", icon: BarChart3 },
  { href: "/evidence", label: "Evidence Center", icon: FileCheck2 },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, projects, activeProject, setActiveProjectId, loading, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();

  const [mobileOpen, setMobileOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [lastWsEvent, setLastWsEvent] = useState<string>("Waiting for stream");

  const fetchAlerts = useCallback(async () => {
    if (!activeProject) return;
    try {
      const data = await apiFetch<AlertItem[]>(
        `/api/v1/monitoring/projects/${activeProject.id}/alerts?status_filter=open`
      );
      setAlerts(data);
    } catch {
      // ignore background poll error
    }
  }, [activeProject]);

  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login");
    }
  }, [loading, user, router]);

  useEffect(() => {
    void fetchAlerts();
  }, [fetchAlerts]);

  const { connected } = useProjectWebSocket(activeProject?.id, (msg) => {
    setLastWsEvent(`${msg.event} @ ${new Date().toLocaleTimeString()}`);
    void fetchAlerts();
  });

  const handleAck = async (alertId: number) => {
    try {
      await apiFetch(`/api/v1/monitoring/alerts/${alertId}/acknowledge`, { method: "POST" });
      await fetchAlerts();
    } catch {
      // handled in UI if needed
    }
  };

  const handleResolveAlert = async (alertId: number) => {
    try {
      await apiFetch(`/api/v1/monitoring/alerts/${alertId}/resolve`, { method: "POST" });
      await fetchAlerts();
    } catch {
      // handled in UI if needed
    }
  };

  if (loading || !user) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-ops-grid">
        <div className="liquid-glass rounded-2xl px-8 py-6 text-center">
          <div className="mx-auto mb-3 h-8 w-8 animate-spin rounded-full border-2 border-cyber-400 border-t-transparent" />
          <p className="text-sm text-slate-400">Initializing OpsTwin AI Command Center...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex min-h-screen bg-ops-grid">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:w-64 lg:flex-col lg:fixed lg:inset-y-0 border-r border-slate-200/10 bg-navy-950/75 backdrop-blur-2xl text-slate-100 z-30">
        <div className="flex h-16 items-center gap-3 px-5 border-b border-white/10">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-electric-500 via-cyber-500 to-aurora-600 shadow-lg shadow-electric-500/30">
            <Network className="h-5 w-5 text-white" />
          </div>
          <div>
            <div className="text-sm font-bold tracking-wide text-white">OpsTwin AI</div>
            <div className="text-[11px] text-cyber-400">Reliability Twin</div>
          </div>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all ${
                  active
                    ? "bg-gradient-to-r from-electric-600/35 to-aurora-600/25 text-white border border-cyber-400/30 shadow-sm"
                    : "text-slate-300 hover:bg-white/5 hover:text-white"
                }`}
              >
                <Icon className={`h-4 w-4 ${active ? "text-cyber-400" : "text-slate-400"}`} />
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="border-t border-white/10 p-4 text-xs text-slate-400 space-y-2">
          <div className="flex items-center justify-between">
            <span className="truncate font-medium text-slate-200">{user.full_name}</span>
            <span className="rounded bg-electric-500/20 px-1.5 py-0.5 text-[10px] uppercase text-electric-400">
              {user.role}
            </span>
          </div>
          <div className="truncate text-[11px] text-slate-400">{user.email}</div>
          <button
            onClick={() => {
              logout();
              router.push("/login");
            }}
            className="flex w-full items-center justify-center gap-2 rounded-lg border border-white/10 bg-white/5 py-1.5 text-xs text-slate-300 hover:bg-rose-500/20 hover:text-rose-200 transition"
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-black/60" onClick={() => setMobileOpen(false)} />
          <div className="relative w-72 bg-navy-950 text-slate-100 p-4 flex flex-col z-10">
            <div className="flex items-center justify-between pb-4 border-b border-white/10">
              <span className="font-bold text-white">OpsTwin AI</span>
              <button onClick={() => setMobileOpen(false)} aria-label="Close navigation">
                <X className="h-5 w-5" />
              </button>
            </div>
            <nav className="mt-4 space-y-1 flex-1 overflow-y-auto">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                const active = pathname === item.href;
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    onClick={() => setMobileOpen(false)}
                    className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm ${
                      active ? "bg-electric-600/30 text-white" : "text-slate-300 hover:bg-white/5"
                    }`}
                  >
                    <Icon className="h-4 w-4 text-cyber-400" />
                    {item.label}
                  </Link>
                );
              })}
            </nav>
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 lg:pl-64 flex flex-col min-w-0">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between gap-3 border-b border-slate-200/15 bg-white/60 dark:bg-navy-950/70 backdrop-blur-xl px-4 lg:px-8">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden rounded-lg p-2 hover:bg-slate-500/10"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            {projects.length > 0 && (
              <select
                aria-label="Active Project"
                value={activeProject?.id || ""}
                onChange={(e) => setActiveProjectId(Number(e.target.value))}
                className="rounded-xl border border-slate-300/30 dark:border-white/15 bg-white/70 dark:bg-navy-900/80 px-3 py-1.5 text-xs font-medium focus:outline-none focus:ring-2 focus:ring-cyber-400"
              >
                {projects.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name} ({p.environment})
                  </option>
                ))}
              </select>
            )}
            <div
              title={lastWsEvent}
              className={`hidden sm:inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-medium ${
                connected
                  ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-500 dark:text-emerald-300"
                  : "border-amber-500/30 bg-amber-500/10 text-amber-500 dark:text-amber-300"
              }`}
            >
              {connected ? <Wifi className="h-3.5 w-3.5" /> : <WifiOff className="h-3.5 w-3.5" />}
              {connected ? "Live WS Connected" : "Polling Mode"}
            </div>
          </div>

          <div className="flex items-center gap-2 relative">
            <button
              onClick={toggleTheme}
              aria-label="Toggle color theme"
              className="rounded-xl border border-slate-300/30 dark:border-white/15 p-2 hover:bg-slate-500/10 transition"
            >
              {theme === "dark" ? <Sun className="h-4 w-4 text-amber-300" /> : <Moon className="h-4 w-4 text-navy-800" />}
            </button>

            <button
              onClick={() => setNotifOpen((v) => !v)}
              aria-label="Notifications"
              className="relative rounded-xl border border-slate-300/30 dark:border-white/15 p-2 hover:bg-slate-500/10 transition"
            >
              <Bell className="h-4 w-4" />
              {alerts.length > 0 && (
                <span className="absolute -right-1 -top-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-rose-500 px-1 text-[10px] font-bold text-white">
                  {alerts.length}
                </span>
              )}
            </button>

            {notifOpen && (
              <div className="absolute right-0 top-12 w-80 sm:w-96 liquid-glass rounded-2xl p-4 shadow-2xl z-40">
                <div className="flex items-center justify-between pb-2 border-b border-white/10">
                  <span className="text-sm font-semibold">Notification Center</span>
                  <button
                    onClick={() => setNotifOpen(false)}
                    className="text-xs text-slate-400 hover:text-white"
                  >
                    Close
                  </button>
                </div>
                <div className="mt-3 max-h-72 space-y-2 overflow-y-auto">
                  {alerts.length === 0 ? (
                    <div className="flex items-center gap-2 py-4 text-xs text-slate-400 justify-center">
                      <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                      No open alerts
                    </div>
                  ) : (
                    alerts.map((al) => (
                      <div
                        key={al.id}
                        className="rounded-xl border border-white/10 bg-white/5 p-2.5 text-xs space-y-1.5"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <StatusBadge value={al.severity} />
                          <span className="text-[10px] text-slate-400">
                            {new Date(al.created_at).toLocaleTimeString()}
                          </span>
                        </div>
                        <p className="font-medium">{al.title}</p>
                        {user.role !== "viewer" && (
                          <div className="flex items-center gap-3">
                            <button
                              onClick={() => void handleAck(al.id)}
                              className="text-[11px] text-cyber-400 hover:underline"
                            >
                              Acknowledge
                            </button>
                            <button
                              onClick={() => void handleResolveAlert(al.id)}
                              className="text-[11px] text-emerald-400 hover:underline"
                            >
                              Resolve
                            </button>
                          </div>
                        )}
                      </div>
                    ))
                  )}
                </div>
              </div>
            )}
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-8">
          <motion.div
            key={pathname}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.2 }}
          >
            {children}
          </motion.div>
        </main>
      </div>
    </div>
  );
}
