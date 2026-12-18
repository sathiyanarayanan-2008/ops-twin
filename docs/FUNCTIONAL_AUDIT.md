# Functional & Module Audit (`docs/FUNCTIONAL_AUDIT.md`)

**Audit Date (UTC)**: `2026-12-18`  
**Scope**: Full-stack functional verification across Next.js 14 frontend (12 pages), FastAPI control plane (51 routes + WebSockets), 16-table SQLAlchemy/Alembic database schema, background worker, and 3 isolated lab microservices.

---

## 1. Frontend Pages, Navigation & Interactive Controls
Verified live via Chromium Playwright E2E (`frontend/e2e/opstwin.spec.ts`) with zero `pageerror` or `console.error` events:
- **Landing Page (`/`)**: Verified Design → Build → Operate cards, capability overview, and Sign In / Console navigation.
- **Login & Registration (`/login`)**: Verified Sign In / Register tab switching, form validation, demo role quick-fill buttons (`admin@opstwin.dev`, `operator@opstwin.dev`, `viewer@opstwin.dev`), and JWT session persistence.
- **Overview Dashboard (`/dashboard`)**: Verified KPI cards, Service Health Matrix, Recharts telemetry chart, active alerts list, and `Poll Live Telemetry` trigger.
- **Infrastructure Digital Twin (`/twin`)**: Verified 2D React Flow topology, 3D Three.js WebGL interactive scene, dependency type filter (`all`, `http`, `sql_http`), what-if failure propagation selector, node inspector, refresh, and fullscreen toggle.
- **Live Monitoring (`/monitoring`)**: Verified service table, row selection, historical Recharts chart, auto-refresh toggle, `Poll Now`, SSRF-validated `Register Service` form, threshold editor, and explicit `N/A` rendering for unavailable metrics (distinct from `0.0`).
- **Incidents (`/incidents`)**: Verified severity filter, status filter, search input, `Run Anomaly Sweep`, `New Incident` form, `Run 6-Agent Investigation`, `Workspace` link, and `Resolve`.
- **AI Investigation Workspace (`/investigations`)**: Verified incident selector, `Execute 6-Agent Pipeline`, deterministic fallback notice banner when LLM keys are absent, all 6 agent cards, and `Propose Recommended Recovery`.
- **Failure Simulation Lab (`/simulations`)**: Verified allowlisted lab-only target selector, scenario selector, bounded duration slider (`10..180s`), intensity slider, start/stop controls, and timestamped baseline/during/post-recovery snapshots.
- **Recovery Center (`/recovery`)**: Verified proposal form, human approval queue (`Approve` / `Reject`), cooldown-enforced `Execute & Verify`, and pre/post verification comparison.
- **Cost & Performance Analytics (`/analytics`)**: Verified P50/P95/P99 Recharts bar chart, availability & error summaries, efficiency recommendations, and explicit non-billing cost estimation disclaimer.
- **Operational Evidence Center (`/evidence`)**: Verified `Run 7-Step Benchmark` (selectable `latency_delay` / `http_503`), `Export JSON`, `Export CSV`, `Print Report`, and incident/deployment records.
- **Settings (`/settings`)**: Verified secret-redacted runtime configuration summary, cost-rate editor, RBAC user role selector (admin), and audit trail viewer.
- **Shell Controls**: Verified Dark/Light theme toggle, Notification Center (`Acknowledge` + `Resolve` alert actions), WebSocket status indicator, project switcher, and mobile drawer navigation (`390x844` viewport).

---

## 2. Eight Core Modules — Behavior, Bugs Found & Fixes Applied

| Module | Observed Behavior | Discovered Bugs / Gaps | Applied Fix & Verification |
| :--- | :--- | :--- | :--- |
| **1. Live Monitoring** | Polls `/health` and `/metrics` via `httpx`, computes status, stores `MetricSample`, broadcasts over WS. | Repeated `httpx.AsyncClient` creation without `trust_env=False` caused slow Windows proxy/SSL resolution overhead on localhost polls. | Added `trust_env=False` for internal lab polling (`backend/app/services/monitor.py`). |
| **2. Digital Twin** | Renders config-derived topology in React Flow & Three.js and traverses reverse dependencies for blast radius. | Light React Flow `<Controls />` buttons clashed visually with dark theme; close node spacing caused edge-label overlap. | Set `colorMode="dark"` and widened tier X-spacing in `InfrastructureFlowGraph.tsx`. |
| **3. Anomaly Detection** | Enforces `ANOMALY_MIN_SAMPLES=12` before learned-baseline alerts; computes MAD robust z-scores. | (1) Did not automatically open an `Incident` on severe anomalies. (2) Ongoing outage tail samples poisoned `MAD=0` fallback sigma, masking sustained faults. | (1) Auto-creates `Incident` on `high`/`critical` anomalies (`anomaly.py`). (2) Excluded fault-window sources from baseline pool and used trimmed 80% inliers when `MAD < 1e-6`. Verified in `latency_delay` (+88.01σ) and `http_503` (+33.33σ). |
| **4. Multi-Agent AI** | Runs 6 schema-validated agents (`Observer`, `Detective`, `Impact`, `Recovery`, `FinOps`, `Verification`). | `AgentRun.error_message` was always `None` even when falling back due to timeout/429/503/invalid JSON. | `_call_llm_structured` now returns exact failure reason (`timed out`, `HTTP 429`, `HTTP 503`, `JSONDecodeError`, `ValidationError`) stored on `AgentRun.error_message`. |
| **5. Failure Simulation Lab** | Injects bounded faults strictly on allowlisted lab services; auto-expires past `expires_at`. | Clearing a fault (`/_fault/clear`) left old 60s window errors in `state.error_flags`, making immediate post-recovery checks see stale error rates. | Cleared `state.error_flags` and `state.latencies_ms` on `/_fault/clear` in `lab_services/common.py`. |
| **6. Recovery Orchestrator** | Enforces human approval (`403` if pending/rejected), cooldowns, audit logging, and post-checks. | Cross-tenant `incident_id` IDOR was possible in `create_recovery_proposal`; `execute` didn't re-check `is_lab_service`. | Verified `Incident.project_id == svc.project_id` and `svc.is_lab_service` in `recovery.py`. |
| **7. Cost & Perf Optimizer** | Computes P50/P95/P99 latency, availability, CPU/mem, and user-rate cost estimates with disclaimer. | None blocking; verified `N/A` vs `0` handling and `billing_data_available: false`. | Verified against 240 live telemetry samples in `evidence/performance_summary.json`. |
| **8. Evidence Center** | Aggregates incidents, agent runs, simulations, recovery actions, benchmarks, and deployments; exports JSON/CSV. | (1) CSV export lacked formula-injection protection. (2) Missing `/icon.svg` caused browser `404` console error on page load. | (1) Added `_csv_safe()` CWE-1236 neutralization in `evidence.py`. (2) Added `frontend/src/app/icon.svg` and verified zero console errors via Playwright. |
