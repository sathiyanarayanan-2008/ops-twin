# Unstop Hackathon Submission Content (`docs/UNSTOP_SUBMISSION.md`)

## Project Title
**OpsTwin AI – Multi-Agent Infrastructure Reliability Engineer with Digital Twin**

## Team
**Team Hackers** — Infriqa Design. Build. Operate. Challenge 2026

## Short Project Description
OpsTwin AI is a full-stack AI reliability engineering platform that combines an interactive 2D/3D Infrastructure Digital Twin, statistical MAD z-score anomaly detection, a six-agent investigation pipeline, an isolated failure simulation lab, human-approved recovery orchestration, and exportable operational evidence.

## Detailed Problem Statement
Distributed cloud applications combine API gateways, background workers, databases, and external AI services. When latency degrades or downstream dependencies return HTTP 5xx errors, engineering teams face fragmented dashboards, uncalibrated noisy alerts, unsafe autonomous remediation risks, and a lack of before-and-after operational proof that fixes actually restored baseline SLOs.

## Solution Explanation
OpsTwin AI implements the complete **Design → Build → Operate** engineering lifecycle:
1. **Design (Digital Twin)**: Models explicit service dependencies in 2D (`@xyflow/react`) and 3D (`three.js`) with reverse-dependency blast-radius traversal.
2. **Build (Telemetry, Anomaly Detection & 6-Agent AI)**: Polls registered HTTP endpoints concurrently (distinguishing `N/A` from `0`), detects anomalies using MAD robust z-scores gated by a minimum sample window (`n >= 12`), automatically opens incidents, and orchestrates six schema-validated agents (`Observer`, `Detective`, `Impact`, `Recovery`, `FinOps`, `Verification`) with prompt-injection defense and explicit `deterministic_rules` fallback when LLM keys are absent.
3. **Operate (Safe Lab, Human-Approved Recovery & Evidence)**: Injects bounded, auto-expiring faults strictly into allowlisted lab microservices (`lab-api-gateway`, `lab-backend-worker`, `lab-db-service`), blocks unapproved remediation (`HTTP 403`), verifies post-action health restoration, and exports JSON/CSV/printable evidence bundles.

## Innovation & Novelty
- **Zero-Fabrication Reliability**: Unavailable metrics stay `N/A`, deterministic fallback never poses as an LLM, and cost analytics explicitly separate user-supplied unit estimates from cloud billing data.
- **Role-Sliced 6-Agent Orchestration**: Cuts prompt payload size by `57.13%` (`7128 B -> 3056 B`) while enforcing strict Pydantic schema validation and duplicate-run caching.
- **Closed-Loop Controlled Chaos & Evidence**: Reproducible 7-step experiments automatically prove baseline, degraded, and post-recovery performance (`95.9%` mean latency reduction in `latency_delay` experiment; `0% -> 100%` availability restoration in `http_503` experiment).

## Technology Stack
- **Frontend**: Next.js 14, TypeScript, Tailwind CSS, Framer Motion, React Flow (`@xyflow/react`), Three.js, Recharts
- **Backend**: Python 3.12, FastAPI, SQLAlchemy 2.0, Alembic, WebSockets, Prometheus Client, OpenTelemetry, `httpx`, `argon2-cffi`, `PyJWT`
- **Database**: PostgreSQL 16 (production/Docker) / SQLite (zero-dependency local dev/testing)
- **DevOps & Testing**: Docker, Docker Compose, GitHub Actions, Pytest, Vitest, Playwright, Ruff, Mypy

## Architecture Diagram References
- Visual System Diagram: `docs/diagrams/system_architecture.svg`
- Full Mermaid Suite (Application, Cloud, Multi-Agent, 16-Table DB ERD, Monitoring, Recovery, CI/CD): `docs/CLOUD_ARCHITECTURE.md`

## Operational Evidence Summary
- **Tests**: Pytest `15/15`, Vitest `3/3`, Playwright Chromium E2E `2/2` (0 console errors), static security scan `71/71` files.
- **Experiment 1 (`latency_delay` on `lab-api-gateway`)**: Baseline P50 `42.95 ms` → Degraded P50 `742.11 ms` (`z = +88.01`, auto-incident `#1`) → Verified Recovered P50 `38.33 ms`.
- **Experiment 2 (`http_503` on `lab-db-service`)**: Baseline `100%` up → Degraded `0%` up (all 4 nodes impacted in Digital Twin, auto-incident `#4`) → Verified Recovered `100%` up (`P50 = 35.10 ms`).
- **Evidence Package**: Organized under `evidence/` (`deployment/`, `monitoring/`, `benchmarks/`, `incidents/`, `recovery/`, `security/`, `tests/`, `screenshots/`).

## Submission Links
- **Public GitHub Repository URL**: `PENDING — Push local repository and insert authorized GitHub URL`
- **Live Deployment URL**: `PENDING — Complete Infriqa Studio deployment using docs/INFRIQA_DEPLOYMENT.md (currently verified on local staging-equivalent stack)`
- **Demo Video URL**: `PENDING — Record walkthrough using docs/FINAL_DEMO_SCRIPT.md`
