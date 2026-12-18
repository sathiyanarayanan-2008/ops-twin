"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import {
  Activity,
  ArrowRight,
  Bot,
  FileCheck2,
  FlaskConical,
  Network,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

const LIFECYCLE = [
  {
    phase: "01. Design",
    title: "Infrastructure Digital Twin",
    desc: "Model service topologies, dependencies, and failure blast radius in 2D React Flow and 3D Three.js views.",
    icon: Network,
  },
  {
    phase: "02. Build",
    title: "6-Agent AI Investigation & Safety",
    desc: "Observer, Detective, Impact, Recovery, FinOps, and Verification agents validate root causes with strict schema guarantees.",
    icon: Bot,
  },
  {
    phase: "03. Operate",
    title: "Verify & Prove Reliability",
    desc: "Run bounded failure experiments, enforce human-approved remediation, and export auditable operational evidence.",
    icon: ShieldCheck,
  },
];

const CAPABILITIES = [
  { title: "Live Telemetry", desc: "Real HTTP health, latency, throughput, CPU & memory polling over WebSockets.", icon: Activity },
  { title: "Failure Simulation Lab", desc: "Controlled, bounded fault injection isolated exclusively to allowlisted lab services.", icon: FlaskConical },
  { title: "Multi-Agent Root Cause", desc: "Gemini / OpenAI structured diagnostics with explicit deterministic rule-based fallback.", icon: Sparkles },
  { title: "Operational Evidence", desc: "Timestamped baseline vs degraded vs recovered benchmarks with JSON, CSV & print reports.", icon: FileCheck2 },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-navy-950 text-slate-100 bg-ops-grid">
      <header className="mx-auto flex max-w-7xl items-center justify-between px-6 py-5">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-electric-500 via-cyber-500 to-aurora-600 shadow-lg shadow-electric-500/25">
            <Network className="h-5 w-5 text-white" />
          </div>
          <div>
            <div className="text-base font-bold tracking-wide">OpsTwin AI</div>
            <div className="text-[11px] text-cyber-400">Team Hackers • Infriqa Challenge 2026</div>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <Link
            href="/login"
            className="rounded-xl border border-white/15 px-4 py-2 text-sm font-medium hover:bg-white/10 transition"
          >
            Sign In
          </Link>
          <Link
            href="/dashboard"
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-electric-600 to-aurora-600 px-4 py-2 text-sm font-semibold text-white shadow-lg shadow-electric-600/30 hover:opacity-95 transition"
          >
            Launch Console
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-6 pb-20 pt-10">
        <motion.section
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35 }}
          className="text-center max-w-4xl mx-auto"
        >
          <div className="inline-flex items-center gap-2 rounded-full border border-cyber-400/30 bg-cyber-500/10 px-4 py-1.5 text-xs font-medium text-cyber-400">
            Infriqa Design. Build. Operate. Challenge 2026
          </div>
          <h1 className="mt-6 text-4xl sm:text-6xl font-extrabold tracking-tight bg-gradient-to-r from-white via-electric-400 to-cyber-400 bg-clip-text text-transparent">
            Multi-Agent Infrastructure Reliability Engineer with Digital Twin
          </h1>
          <p className="mt-5 text-base sm:text-lg text-slate-300 leading-relaxed">
            Monitor distributed services with real telemetry, detect statistical anomalies, simulate
            bounded failures in an isolated lab, investigate root causes with six specialized AI
            agents, and execute human-approved recovery backed by verifiable operational evidence.
          </p>
          <div className="mt-8 flex flex-wrap items-center justify-center gap-4">
            <Link
              href="/login"
              className="inline-flex items-center gap-2 rounded-2xl bg-gradient-to-r from-electric-600 via-cyan-600 to-aurora-600 px-7 py-3.5 text-sm font-semibold text-white shadow-xl shadow-electric-600/30 hover:scale-[1.01] transition"
            >
              Open Command Center
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              href="/twin"
              className="inline-flex items-center gap-2 rounded-2xl border border-white/15 bg-white/5 px-6 py-3.5 text-sm font-semibold text-slate-200 hover:bg-white/10 transition"
            >
              Explore Digital Twin
            </Link>
          </div>
        </motion.section>

        <section className="mt-16 grid gap-6 md:grid-cols-3">
          {LIFECYCLE.map((item) => {
            const Icon = item.icon;
            return (
              <div key={item.phase} className="liquid-glass rounded-2xl p-6 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold uppercase tracking-wider text-cyber-400">
                    {item.phase}
                  </span>
                  <Icon className="h-5 w-5 text-electric-400" />
                </div>
                <h2 className="text-lg font-bold text-white">{item.title}</h2>
                <p className="text-sm text-slate-300 leading-relaxed">{item.desc}</p>
              </div>
            );
          })}
        </section>

        <section className="mt-12 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {CAPABILITIES.map((cap) => {
            const Icon = cap.icon;
            return (
              <div key={cap.title} className="liquid-glass rounded-2xl p-5 space-y-2">
                <Icon className="h-5 w-5 text-cyber-400" />
                <h3 className="text-sm font-semibold text-white">{cap.title}</h3>
                <p className="text-xs text-slate-400 leading-relaxed">{cap.desc}</p>
              </div>
            );
          })}
        </section>
      </main>
    </div>
  );
}
