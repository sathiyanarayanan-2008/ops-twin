# Design → Build → Operate Walkthrough Script (`docs/DEMO_SCRIPT.md`)

**Duration**: ~4 minutes | **Team**: Team Hackers | **Challenge**: Infriqa Design. Build. Operate. 2026

## 1. Introduction & Design (0:00 – 1:00)
- Open **Landing Page (`/`)** and introduce **OpsTwin AI** — an AI-powered Infrastructure Reliability Engineer with a Digital Twin built for the Design → Build → Operate lifecycle.
- Sign in on **`/login`** using the seeded Demo Operator credentials (`operator@opstwin.dev`).
- Open **Digital Twin (`/twin`)**:
  - Toggle between the **2D React Flow dependency topology** and the **3D Three.js interactive Digital Twin**.
  - Select `Lab DB Service` in the *What-if failure* dropdown to demonstrate upstream blast-radius propagation across `lab-backend-worker` and `lab-api-gateway`.

## 2. Build & Live Monitoring (1:00 – 2:00)
- Navigate to **Live Monitoring (`/monitoring`)** and click **Poll Now** to collect real HTTP latency, status, CPU, memory, and uptime metrics from the 3 isolated lab microservices.
- Point out how unavailable metrics render honestly as `N/A` rather than `0`, and explain SSRF protection on service registration.

## 3. Operate: Simulate → Detect → Investigate → Recover (2:00 – 3:30)
- Go to **Failure Simulation Lab (`/simulations`)**, choose `Lab API Gateway` and `Artificial Response Delay (latency_delay)`, and click **Inject Controlled Fault**.
- Show the **During Failure** latency spike (~562 ms) vs **Baseline** (~35 ms).
- Go to **Incidents (`/incidents`)**, run **Anomaly Sweep**, open an incident, and launch **Run 6-Agent Investigation**.
- On **AI Investigation Workspace (`/investigations`)**, walk through all 6 structured agent cards (`Observer`, `Detective`, `Impact`, `Recovery`, `FinOps`, `Verification`), highlighting the transparent mode indicator (`deterministic_rules` when no LLM key is set, or Gemini/OpenAI when configured) and click **Propose Recommended Recovery**.
- On **Recovery Center (`/recovery`)**, demonstrate that execution is blocked until human **Approve**, then click **Execute & Verify** to clear the fault and confirm post-recovery health.

## 4. Prove Value with Operational Evidence (3:30 – 4:00)
- Open **Cost & Performance Analytics (`/analytics`)** to show P50/P95/P99 latency percentiles and transparent user-supplied cost estimates.
- Open **Evidence Center (`/evidence`)**, show the live **7-Step Benchmark** results (`93.7%` latency recovery from `562.48 ms` to `35.41 ms`), and export JSON/CSV & printable evidence reports.
