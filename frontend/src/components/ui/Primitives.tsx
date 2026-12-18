"use client";

import React from "react";
import { AlertTriangle, Inbox } from "lucide-react";

export function LiquidGlassCard({
  children,
  className = "",
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div className={`liquid-glass rounded-2xl p-5 transition-all duration-200 ${className}`}>
      {children}
    </div>
  );
}

const STATUS_STYLES: Record<string, string> = {
  healthy: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
  up: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
  resolved: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
  completed: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
  approved: "bg-cyan-500/15 text-cyan-400 border-cyan-500/30",
  executed: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
  degraded: "bg-amber-500/15 text-amber-400 border-amber-500/30",
  warning: "bg-amber-500/15 text-amber-400 border-amber-500/30",
  medium: "bg-amber-500/15 text-amber-400 border-amber-500/30",
  pending: "bg-amber-500/15 text-amber-400 border-amber-500/30",
  investigated: "bg-indigo-500/15 text-indigo-300 border-indigo-500/30",
  active: "bg-purple-500/15 text-purple-300 border-purple-500/30",
  down: "bg-rose-500/15 text-rose-400 border-rose-500/30",
  critical: "bg-rose-500/15 text-rose-400 border-rose-500/30",
  high: "bg-rose-500/15 text-rose-400 border-rose-500/30",
  open: "bg-rose-500/15 text-rose-400 border-rose-500/30",
  rejected: "bg-slate-500/15 text-slate-400 border-slate-500/30",
  stopped: "bg-slate-500/15 text-slate-400 border-slate-500/30",
  unknown: "bg-slate-500/15 text-slate-400 border-slate-500/30",
};

export function StatusBadge({ value }: { value: string }) {
  const key = (value || "unknown").toLowerCase();
  const style = STATUS_STYLES[key] || STATUS_STYLES.unknown;
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${style}`}
    >
      <span className="h-1.5 w-1.5 rounded-full bg-current" />
      {value}
    </span>
  );
}

export function SkeletonCard({ lines = 3 }: { lines?: number }) {
  return (
    <div className="liquid-glass rounded-2xl p-5 animate-pulse space-y-3">
      <div className="h-4 w-1/3 rounded bg-slate-500/20" />
      {Array.from({ length: lines }).map((_, idx) => (
        <div key={idx} className="h-3 w-full rounded bg-slate-500/15" />
      ))}
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <LiquidGlassCard className="flex flex-col items-center justify-center py-12 text-center">
      <div className="mb-3 rounded-2xl bg-electric-500/10 p-3 text-electric-400">
        <Inbox className="h-7 w-7" />
      </div>
      <h3 className="text-base font-semibold">{title}</h3>
      <p className="mt-1 max-w-md text-sm text-slate-500 dark:text-slate-400">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </LiquidGlassCard>
  );
}

export function ErrorBanner({
  message,
  onRetry,
}: {
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div className="flex items-center justify-between gap-3 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
      <div className="flex items-center gap-2.5">
        <AlertTriangle className="h-4 w-4 shrink-0 text-rose-400" />
        <span>{message}</span>
      </div>
      {onRetry && (
        <button
          onClick={onRetry}
          className="rounded-lg border border-rose-400/30 px-3 py-1 text-xs font-medium hover:bg-rose-500/20"
        >
          Retry
        </button>
      )}
    </div>
  );
}

export function formatMetric(
  value: number | null | undefined,
  suffix = "",
  digits = 1
): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "N/A";
  }
  return `${value.toFixed(digits)}${suffix}`;
}
