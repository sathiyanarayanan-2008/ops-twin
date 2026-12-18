# Final Hackathon Walkthrough Video Script (`docs/FINAL_DEMO_SCRIPT.md`)

**Target Duration**: `4:30 – 5:00` | **Team**: Team Hackers | **Project**: OpsTwin AI

## Screen Recording Preparation
1. Start the local stack using `.\scripts\start_local.ps1` (Lab Services `:9101-9103`, FastAPI `:8000`, Worker, Next.js `:3000`).
2. Record at `1440x900` or `1920x1080` in Dark Mode for maximum visual contrast.
3. Verify `GET http://127.0.0.1:8000/ready` returns `{"ready": true}` before starting capture.

---

## Segment 1 — 0:00 to 0:30: Introduction & Problem
- **Screen**: Open Landing Page (`http://127.0.0.1:3000/`).
- **Narration**: *"Hi, we are Team Hackers, presenting OpsTwin AI — a Multi-Agent Infrastructure Reliability Engineer with a Digital Twin built for the Infriqa Design. Build. Operate. Challenge 2026. Distributed cloud apps often suffer from fragmented monitoring, noisy alerts, unsafe autonomous remediation, and missing proof of recovery. OpsTwin AI solves this by unifying the entire Design → Build → Operate lifecycle in one verifiable platform."*

## Segment 2 — 0:30 to 1:15: System Architecture & Infriqa Integration
- **Screen**: Scroll briefly across the Design/Build/Operate cards on `/`, then open `/login`, click **Demo Operator**, and click **Sign In** to land on `/dashboard`. Switch quickly to **Digital Twin (`/twin`)**.
- **Narration**: *"Under the hood, OpsTwin AI pairs a Next.js 14 TypeScript command center with a FastAPI control plane, a dedicated async worker, a 16-table PostgreSQL/Alembic schema, and Prometheus + OpenTelemetry instrumentation. Every component is containerized and mapped to Infriqa Studio & Infriqa Managed deployment workflows. Here in the Digital Twin, we visualize our live service topology in React Flow 2D and Three.js 3D—toggle **3D Twin**—derived strictly from service configuration."*
- **Action**: Toggle `2D Topology` ↔ `3D Twin`, then select `Lab DB Service` in the *What-if failure* dropdown to highlight cascading upstream impact.

## Segment 3 — 1:15 to 2:00: Application Features & Live Monitoring
- **Screen**: Navigate to **Live Monitoring (`/monitoring`)**.
- **Narration**: *"In Live Monitoring, our concurrent httpx poller probes real HTTP `/health` and `/metrics` endpoints over WebSockets. Notice we never fabricate data—unavailable fields render honestly as N/A rather than zero, and external service registration enforces strict SSRF protection against private and cloud-metadata IPs."*
- **Action**: Click **Poll Now** to show live latency, CPU, memory, and uptime updating in real time.

## Segment 4 — 2:00 to 3:15: Controlled Incident, AI Investigation & Approved Recovery
- **Screen**:
  1. Navigate to **Simulation Lab (`/simulations`)**, select `Lab API Gateway` + `Artificial Response Delay`, and click **Inject Controlled Fault**.
  2. Navigate to **Incidents (`/incidents`)**, click **Run Anomaly Sweep** (showing MAD robust z-score detection and automatic incident creation), then click **Run 6-Agent Investigation**.
  3. On **AI Investigation Workspace (`/investigations`)**, scroll through all 6 agent cards (`Observer`, `Detective`, `Impact`, `Recovery`, `FinOps`, `Verification`), pointing out the honest `deterministic_rules` mode indicator (or LLM mode if key configured).
  4. Click **Propose Recommended Recovery** → lands on **Recovery Center (`/recovery`)**.
  5. Show the proposal is `pending`, click **Approve**, then click **Execute & Verify**.
- **Narration**: *"To safely demonstrate reliability, our Simulation Lab restricts fault injection exclusively to isolated lab microservices with bounded durations. When we inject a latency fault, our MAD z-score detector flags the spike, automatically opens an incident, and triggers six specialized schema-validated agents. Crucially, AI cannot execute shell commands or remediate autonomously—every state-changing recovery requires explicit human approval before clearing the fault and verifying post-recovery health."*

## Segment 5 — 3:15 to 4:15: Actual Performance Benchmarks & Operational Evidence
- **Screen**: Navigate to **Cost & Perf (`/analytics`)**, then **Evidence Center (`/evidence`)**.
- **Narration**: *"On Cost & Performance Analytics, OpsTwin computes real P50, P95, and P99 latency percentiles and transparently labels user-supplied cost estimates without claiming unverified cloud billing savings. In the Operational Evidence Center, our controlled experiments measured `latency_delay` recovery from `742.11 ms` P50 back down to `38.33 ms`, and `http_503` recovery from `0%` availability back to `100%`—all exportable as CWE-1236 sanitized CSV, JSON, or printable incident reports."*
- **Action**: Click **Export JSON** / **Export CSV** to demonstrate instant evidence download.

## Segment 6 — 4:15 to 5:00: Innovation, Deployment & Conclusion
- **Screen**: Show **Settings (`/settings`)** (displaying redacted runtime config, SSRF allowlist, RBAC roles, and immutable audit trail) and conclude on `/dashboard`.
- **Narration**: *"OpsTwin AI delivers real telemetry, statistical anomaly detection, six role-sliced AI agents, human-gated recovery, and automated operational evidence—verified across 15 backend tests, 3 frontend unit tests, and Playwright Chromium E2E checks. Thank you from Team Hackers!"*
