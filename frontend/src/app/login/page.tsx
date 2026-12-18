"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Lock, Mail, Network, Shield, UserPlus } from "lucide-react";
import { apiFetch, User } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { ErrorBanner, LiquidGlassCard } from "@/components/ui/Primitives";

interface AuthResponse {
  access_token: string;
  user: User;
}

const DEMO_ACCOUNTS = [
  { label: "Demo Admin", email: "admin@opstwin.dev", pass: "OpsTwinAdmin!2026" },
  { label: "Demo Operator", email: "operator@opstwin.dev", pass: "OpsTwinOps!2026" },
  { label: "Demo Viewer", email: "viewer@opstwin.dev", pass: "OpsTwinView!2026" },
];

export default function LoginPage() {
  const router = useRouter();
  const { loginWithToken } = useAuth();

  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [orgName, setOrgName] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [demoEnabled, setDemoEnabled] = useState(false);

  useEffect(() => {
    apiFetch<{ demo_login_enabled: boolean }>("/api/v1/auth/capabilities")
      .then((res) => setDemoEnabled(Boolean(res.demo_login_enabled)))
      .catch(() => setDemoEnabled(false));
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const endpoint = mode === "login" ? "/api/v1/auth/login" : "/api/v1/auth/register";
      const body =
        mode === "login"
          ? { email, password }
          : {
              email,
              password,
              full_name: fullName,
              organization_name: orgName.trim() || null,
            };
      const res = await apiFetch<AuthResponse>(endpoint, {
        method: "POST",
        body: JSON.stringify(body),
      });
      await loginWithToken(res.access_token, res.user);
      router.push("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-navy-950 text-slate-100 bg-ops-grid p-4">
      <div className="w-full max-w-md space-y-5">
        <div className="text-center space-y-2">
          <Link href="/" className="inline-flex items-center gap-2.5 text-white">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-electric-500 via-cyber-500 to-aurora-600">
              <Network className="h-5 w-5" />
            </div>
            <span className="text-xl font-bold">OpsTwin AI</span>
          </Link>
          <p className="text-xs text-slate-400">
            Secure RBAC Access • Team Hackers Reliability Platform
          </p>
        </div>

        <LiquidGlassCard>
          <div className="grid grid-cols-2 gap-2 rounded-xl bg-white/5 p-1 mb-5">
            <button
              type="button"
              onClick={() => setMode("login")}
              className={`rounded-lg py-2 text-xs font-semibold transition ${
                mode === "login" ? "bg-electric-600 text-white" : "text-slate-400 hover:text-white"
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => setMode("register")}
              className={`rounded-lg py-2 text-xs font-semibold transition ${
                mode === "register" ? "bg-electric-600 text-white" : "text-slate-400 hover:text-white"
              }`}
            >
              Register Account
            </button>
          </div>

          {error && (
            <div className="mb-4">
              <ErrorBanner message={error} />
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === "register" && (
              <>
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1">Full Name</label>
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Alex Rivera"
                    className="w-full rounded-xl border border-white/15 bg-navy-900/70 px-3 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-cyber-400"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1">
                    Organization Name (optional — creates new tenant)
                  </label>
                  <input
                    type="text"
                    value={orgName}
                    onChange={(e) => setOrgName(e.target.value)}
                    placeholder="Leave blank to join Team Hackers lab"
                    className="w-full rounded-xl border border-white/15 bg-navy-900/70 px-3 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-cyber-400"
                  />
                </div>
              </>
            )}

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Email</label>
              <div className="relative">
                <Mail className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="operator@opstwin.dev"
                  className="w-full rounded-xl border border-white/15 bg-navy-900/70 pl-9 pr-3 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-cyber-400"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Password</label>
              <div className="relative">
                <Lock className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
                <input
                  type="password"
                  required
                  minLength={8}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Minimum 8 characters"
                  className="w-full rounded-xl border border-white/15 bg-navy-900/70 pl-9 pr-3 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-cyber-400"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-electric-600 to-aurora-600 py-2.5 text-sm font-semibold text-white hover:opacity-95 disabled:opacity-50"
            >
              {mode === "login" ? <Shield className="h-4 w-4" /> : <UserPlus className="h-4 w-4" />}
              {submitting ? "Authenticating..." : mode === "login" ? "Sign In" : "Create Account"}
            </button>
          </form>

          {mode === "login" && demoEnabled && (
            <div className="mt-5 border-t border-white/10 pt-4">
              <div className="text-[11px] text-slate-400 mb-2">
                Seeded Local Lab Demo Accounts (for local evaluation):
              </div>
              <div className="grid grid-cols-3 gap-2">
                {DEMO_ACCOUNTS.map((acc) => (
                  <button
                    key={acc.email}
                    type="button"
                    onClick={() => {
                      setEmail(acc.email);
                      setPassword(acc.pass);
                    }}
                    className="rounded-lg border border-white/10 bg-white/5 px-2 py-1.5 text-[11px] text-cyber-400 hover:bg-white/10"
                  >
                    {acc.label}
                  </button>
                ))}
              </div>
            </div>
          )}
        </LiquidGlassCard>
      </div>
    </div>
  );
}
