# OpsTwin AI — Multi-Agent Infrastructure Reliability Engineer with Digital Twin

> **Team Hackers** • **Infriqa Design. Build. Operate. Challenge 2026**  
> Monitor distributed services with real telemetry, visualize blast radius in a 2D/3D Digital Twin, detect statistical anomalies, investigate with six specialized AI agents, test safely in an isolated Failure Simulation Lab, and execute human-approved recovery backed by verifiable operational evidence.

![OpsTwin AI System Architecture](docs/diagrams/system_architecture.svg)

---

## Table of Contents
- [Problem Statement & Solution](#problem-statement--solution)
- [Real-World Use Cases & Innovation](#real-world-use-cases--innovation)
- [Core Modules & Six AI Agents](#core-modules--six-ai-agents)
- [Technology Stack](#technology-stack)
- [Installation & Local Startup](#installation--local-startup)
- [Docker & Infriqa Deployment](#docker--infriqa-deployment)
- [Screenshots](#screenshots)
- [Verified Benchmarks & Test Results](#verified-benchmarks--test-results)
- [Security Features](#security-features)
- [Known Limitations & Pending Links](#known-limitations--pending-links)
- [Documentation Index](#documentation-index)

---

## Problem Statement & Solution

### Problem
Modern distributed applications combine API gateways, asynchronous workers, databases, and external AI providers. When latency spikes or downstream dependencies return errors, engineering teams struggle with:
1. Fragmented telemetry, dependency maps, and incident timelines across disconnected tools.
2. Static threshold alerts that miss statistical distribution shifts—or naive ML alerts that fire before baseline history exists.
3. Unsafe autonomous AI remediation proposals that risk destructive changes without human oversight.
4. Missing before-and-after operational evidence proving that a fix actually restored baseline SLOs.

### Proposed Solution
OpsTwin AI implements the complete **Design → Build → Operate** reliability engineering lifecycle:
- **Design**: Configuration-derived 2D (`@xyflow/react`) and 3D (`Three.js`) Infrastructure Digital Twin with reverse-dependency blast-radius analysis.
- **Build**: FastAPI control plane, PostgreSQL/SQLAlchemy/Alembic persistence (16 tables), concurrent `httpx` telemetry polling, MAD robust z-score anomaly detection with automatic incident creation, and six Pydantic-validated AI agents with prompt-injection defense and explicit `deterministic_rules` fallback.
- **Operate**: Isolated Failure Simulation Lab restricted to allowlisted demo services, mandatory human-approval recovery gates with cooldowns and post-action verification, Prometheus/OpenTelemetry instrumentation, and CWE-1236 sanitized JSON/CSV/print evidence exports.

---

## Real-World Use Cases & Innovation
- **Pre-Production Chaos Verification**: Validate how an API gateway or database outage cascades upstream before shipping releases.
- **Autonomous Triage with Human Control**: Accelerate root-cause investigation across 6 specialized roles while keeping humans strictly in charge of state-changing recovery.
- **Audit-Ready Reliability Proof**: Export timestamped baseline, degraded, and post-recovery measurements for postmortems, compliance, and hackathon/release reviews.
- **Key Differentiators**:
  - **Zero-Fabrication Telemetry**: Unavailable metrics display as `N/A` (never `0`), and `deterministic_rules` diagnostics never claim to be LLM-generated.
  - **Role-Sliced AI Context**: Reduces 6-agent prompt payload size by **57.13%** (`7128 B → 3056 B`) while preventing duplicate redundant runs.
  - **Dual-Mode Twin**: Instant switching between interactive 2D React Flow topology and interactive 3D Three.js scene.

---

## Core Modules & Six AI Agents

### Eight Core Modules
1. **Live Infrastructure Monitoring** (`backend/app/services/monitor.py`) — Concurrent HTTP `/health` & `/metrics` probing, thresholds, WebSockets.
2. **Infrastructure Digital Twin** (`backend/app/services/twin.py`) — 2D/3D dependency graph & reverse blast-radius propagation.
3. **Statistical Anomaly Detection** (`backend/app/services/anomaly.py`) — Minimum baseline window (`n >= 12`), MAD z-score with trimmed inlier protection, auto-incident creation.
4. **Multi-Agent AI Investigation** (`backend/app/services/agents.py`) — Gemini / OpenAI-compatible + `deterministic_rules` fallback.
5. **Failure Simulation Lab** (`lab_services/`, `backend/app/services/simulator.py`) — Bounded `latency_delay`, `http_503`, `unavailable`, `cpu_pressure` restricted to allowlisted lab services.
6. **Recovery Orchestrator** (`backend/app/services/recovery.py`) — Human approval gate, cooldowns, audit log, post-check verification.
7. **Cost & Performance Optimizer** (`backend/app/services/analytics.py`) — P50/P95/P99 latency, availability, efficiency tips, user-rate cost estimator.
8. **Operational Evidence Center** (`backend/app/services/evidence.py`) — JSON/CSV exports, printable report, live 7-step benchmark runner.

### Six Specialized AI Agents
1. **Observer Agent** — Summarizes latest availability, latency, error rate, and resource signals.
2. **Detective Agent** — Correlates open alerts, errors, and active simulations to infer probable root cause.
3. **Impact Agent** — Quantifies affected upstream/downstream services from the Digital Twin.
4. **Recovery Agent** — Recommends safe allowlisted remediation actions requiring human approval.
5. **FinOps Agent** — Analyzes CPU/memory utilization and user-supplied hourly cost rates (labeled non-billing).
6. **Verification Agent** — Defines objective post-recovery verification criteria against baseline metrics.

---

## Technology Stack
- **Frontend**: Next.js 14 (App Router), TypeScript, Tailwind CSS, Framer Motion, React Flow (`@xyflow/react`), Three.js, Recharts, Lucide React
- **Backend**: Python 3.12, FastAPI, Uvicorn, SQLAlchemy 2.0, Alembic, `httpx`, `argon2-cffi`, `PyJWT`, `psutil`, Prometheus Client, OpenTelemetry
- **Database**: PostgreSQL 16 (production/Docker) • SQLite (zero-dependency local development & testing)
- **Testing & CI/CD**: Pytest, Vitest, Playwright (Chromium), Ruff, Mypy, ESLint, Docker, Docker Compose, GitHub Actions

---

## Installation & Local Startup

### 1. Prerequisites
- Python 3.12+
- Node.js 20+ (use `npm.cmd` on Windows PowerShell if execution policy blocks `npm.ps1`)
- Optional: Docker & Docker Compose for containerized PostgreSQL 16 deployment

### 2. Environment Configuration
Copy `.env.example` to `.env` if overriding defaults (local SQLite development runs out-of-the-box):
```bash
cp .env.example .env
```
Key variables (see [.env.example](.env.example)):
- `DATABASE_URL` (`postgresql+psycopg://...` in production, `sqlite:///./opstwin_local.db` locally)
- `JWT_SECRET_KEY` (required non-default 64-char secret when `ENVIRONMENT=production`)
- `ENVIRONMENT` (`development`, `staging`, `production`, `test`) & `ALLOW_DEMO_SEED` (`false` in production)
- `CORS_ORIGINS` (comma-separated explicit origins; `*` is blocked)
- `AI_PROVIDER` (`none`, `gemini`, `openai_compatible`), `GEMINI_API_KEY`, `OPENAI_API_KEY`

### 3. Install Dependencies & Run Migrations
```bash
# Backend & Lab Services
python -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
cd backend && .\.venv\Scripts\alembic.exe upgrade head && cd ..

# Frontend
cd frontend && npm.cmd install && cd ..
```

### 4. Start Locally
Windows PowerShell unified launcher:
```powershell
.\scripts\start_local.ps1
```
Or start each process manually:
```bash
# Terminal 1: Isolated Lab Microservices (:9101, :9102, :9103)
backend/.venv/Scripts/python.exe -m lab_services.run_all

# Terminal 2: FastAPI Control Plane (:8000)
cd backend && .\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000

# Terminal 3: Background Telemetry Worker
cd backend && .\.venv\Scripts\python.exe -m app.worker

# Terminal 4: Next.js Frontend (:3000)
cd frontend && npm.cmd run dev
```

Seeded local development accounts (automatically disabled in `ENVIRONMENT=production`):
- Admin: `admin@opstwin.dev` / `OpsTwinAdmin!2026`
- Operator: `operator@opstwin.dev` / `OpsTwinOps!2026`
- Viewer: `viewer@opstwin.dev` / `OpsTwinView!2026`

---

## Docker & Infriqa Deployment

### Docker Compose (Local / Staging)
```bash
docker compose up -d --build
```
Production override (enforces secrets, disables demo seeding, adds optional Prometheus profile):
```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml --profile monitoring up -d --build
```

### Infriqa Deployment Status
- **Status**: **Deployment-Ready (Not Yet Deployed to Infriqa Cloud)** — No Infriqa platform credentials, GitHub remote push, or local Docker daemon were available in this workspace.
- **Manual Steps**: Follow [docs/INFRIQA_DEPLOYMENT.md](docs/INFRIQA_DEPLOYMENT.md) to push to GitHub, connect the Infriqa Studio GitHub App for AST inspection, provision Managed PostgreSQL 16, set production secrets, and approve rollout.

---

## Screenshots

| Command Center Dashboard | 2D & 3D Infrastructure Digital Twin |
| :---: | :---: |
| ![Dashboard](evidence/screenshots/03-dashboard.png) | ![Digital Twin 2D](evidence/screenshots/04-digital-twin.png) |
| ![Digital Twin 3D](evidence/screenshots/04b-digital-twin-3d.png) | ![AI Investigation Workspace](evidence/screenshots/07-investigations.png) |

All 13 Chromium screenshots are available in [evidence/screenshots/](evidence/screenshots/).

---

## Verified Benchmarks & Test Results

### Controlled Reliability Experiments (`scripts/run_audit_experiments.py`)
| Experiment | Baseline (`n=14`) | Degraded (`n=5`) | Post-Recovery (`n=10`) | Key Outcome |
| :--- | :---: | :---: | :---: | :--- |
| **Exp 1: `latency_delay` (`lab-api-gateway`)** | P50 `42.95 ms`, `100%` up | P50 `742.11 ms`, `z = +88.01` | P50 `38.33 ms`, `100%` up | Auto-incident `#1`, unapproved `403`, verified recovery (`3794.26 ms`) |
| **Exp 2: `http_503` (`lab-db-service`)** | `100%` up, `0%` err | `0%` up, `21.33%` mean err | `100%` up, `0%` err (`P50 35.10 ms`) | Auto-incident `#4`, 4-node Twin blast radius, verified recovery (`2027.94 ms`) |

### Performance Optimizations (`scripts/benchmark_optimization.py`)
- **Concurrent Project Polling (`n=10`)**: `2367.47 ms → 1121.51 ms` avg (**-52.63%**), max `3551.58 ms → 1271.63 ms` (**-64.20%**).
- **6-Agent Prompt Payload**: `7128 B (~1782 tok) → 3056 B (~764 tok)` (**-57.13%**).
- **Digital Twin SQL Queries (`n=20`)**: Reduced from `10` (`2N+2`) N+1 queries to `4` constant grouped queries.

### Automated Verification Suites
- **Backend Pytest**: `15 passed, 0 failed` ([pytest_output.txt](evidence/tests/pytest_output.txt))
- **Frontend Vitest**: `3 passed, 0 failed` ([vitest_output.txt](evidence/tests/vitest_output.txt))
- **Playwright Chromium E2E**: `2 passed, 0 failed`, zero console/page errors ([playwright_test_output.txt](evidence/tests/playwright_test_output.txt))
- **Static Checks**: `ruff` pass, `mypy` 0 errors (37 files), `next lint` 0 errors, `tsc --noEmit` pass, `next build` pass, `security_check.py` 71/71 files pass ([security_scan_output.txt](evidence/security/security_scan_output.txt))

---

## Security Features
- Argon2id password hashing + signed HS256 JWTs + RBAC (`admin`, `operator`, `viewer`) + tenant `organization_id` isolation
- SSRF URL validation blocking cloud metadata IPs (`169.254.169.254`), private/loopback networks, and embedded credentials
- Failure simulation & recovery restricted to `is_lab_service && LAB_ALLOWLIST_HOSTS` with mandatory human approval & cooldowns
- CSV formula injection neutralization (`CWE-1236`), SQLAlchemy parameterized queries, CSP/frame security headers, secret redaction in logs, and `<UNTRUSTED_TELEMETRY>` prompt-injection wrapping

---

## Known Limitations & Pending Links
- **External LLM Keys**: `GEMINI_API_KEY` and `OPENAI_API_KEY` are unset locally; live runs use explicitly labeled `deterministic_rules` fallback (LLM error handling & schemas verified via HTTP transport mocks).
- **Rate Limiting**: In-memory per-process limiter; use Redis for multi-replica production scaling.
- **Docker / Postgres**: Verified via Alembic + SQLite locally; Docker Compose & live PostgreSQL 16 execution require a host Docker daemon.
- **Pending Submission URLs**:
  - Public GitHub Repository URL: https://github.com/sathiyanarayanan-2008/ops-twin
  - Live Infriqa Deployment URL: `PENDING (awaiting Infriqa Studio rollout)`
  - Walkthrough Demo Video URL: `PENDING (script ready in docs/FINAL_DEMO_SCRIPT.md)`

---

## Team Details & Documentation Index
**Team Hackers** — Infriqa Design. Build. Operate. Challenge 2026

- [Problem & Solution](docs/PROBLEM_AND_SOLUTION.md) • [Cloud Architecture & Diagrams](docs/CLOUD_ARCHITECTURE.md) • [Multi-Agent AI Design](docs/AI_AGENTS.md)
- [API Reference](docs/API.md) • [Security Architecture](docs/SECURITY.md) • [Security Audit](docs/SECURITY_AUDIT.md)
- [Testing Guide](docs/TESTING.md) • [Test Report](docs/TEST_REPORT.md) • [Functional Audit](docs/FUNCTIONAL_AUDIT.md)
- [Performance Benchmarks](docs/PERFORMANCE_BENCHMARKS.md) • [Incident Case Studies](docs/INCIDENT_CASE_STUDY.md) • [Operational Evidence](docs/OPERATIONAL_EVIDENCE.md)
- [CI/CD Guide](docs/CI_CD.md) • [Production Monitoring](docs/PRODUCTION_MONITORING.md) • [Operations Runbook](docs/OPERATIONS_RUNBOOK.md) • [Disaster Recovery](docs/DISASTER_RECOVERY.md)
- [Infriqa Deployment Guide](docs/INFRIQA_DEPLOYMENT.md) • [Deployment Verification](docs/DEPLOYMENT_VERIFICATION.md) • [Production Readiness](docs/PRODUCTION_READINESS.md)
- [Judging Criteria Mapping](docs/JUDGING_CRITERIA.md) • [Unstop Submission Copy](docs/UNSTOP_SUBMISSION.md) • [Final Demo Script](docs/FINAL_DEMO_SCRIPT.md) • [Submission Checklist](docs/SUBMISSION_CHECKLIST.md)
