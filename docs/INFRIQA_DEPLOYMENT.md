# Infriqa Deployment Guide & Readiness Checklist (`docs/INFRIQA_DEPLOYMENT.md`)

## 1. Infriqa Student Guidelines & Platform Alignment
Per official Infriqa documentation (`https://infriqa.ai`), Infriqa follows a four-stage lifecycle (**Design → Build → Deploy → Operate**) using **Infriqa Studio** and **Infriqa Managed**:
- **GitHub AST Topology Analysis**: Infriqa Studio inspects `Dockerfile`, `docker-compose.yml`, `backend/requirements.txt`, `frontend/package.json`, health/readiness endpoints (`/health`, `/ready`), PostgreSQL dependencies, and worker processes (`python -m app.worker`) via a scoped GitHub App without mutating code unless approved.
- **True API Readiness**: Infriqa Managed validates real backend readiness (`/ready` checking `SELECT 1` on PostgreSQL) rather than proxy-only responses.

## 2. Component Placement Matrix (Verified Local vs Target Infriqa Managed)

| Component | Artifact | Target Infriqa Managed Runtime | Current Local Audit Status |
| :--- | :--- | :--- | :--- |
| Next.js Frontend | `frontend/Dockerfile` | Infriqa Managed Web Container (`:3000`) | Built & verified locally (`next start` + Playwright) |
| FastAPI Control Plane | `backend/Dockerfile` | Infriqa Managed ASGI Container (`:8000`) | Verified locally (`uvicorn` + Pytest `15/15`) |
| Background Worker | `backend/Dockerfile` (`python -m app.worker`) | Infriqa Managed Worker Process | Verified locally (graceful shutdown & polling) |
| PostgreSQL 16 Database | `docker-compose.yml` (`postgres`) | Infriqa Managed PostgreSQL | Alembic schema verified locally via SQLite; Postgres DSN & pool configured |
| Lab Microservices | `lab_services/Dockerfile` | Isolated Infriqa Lab Namespace (`:9101-9103`) | Verified locally across 2 live experiments |
| Prometheus / OTel | `infra/prometheus.yml`, `infra/otel-collector-config.yaml` | Infriqa / External OTel + Prometheus Scraper | `/metrics` & OTel tracing verified locally |

## 3. Current Deployment Blocker (Honest Status)
- **Infriqa Deployment Status**: **Not Yet Deployed to Infriqa Cloud**.
- **Missing Prerequisites in Workspace**:
  1. No GitHub remote repository pushed yet (workspace has no `.git` origin).
  2. No Infriqa Studio workspace session / `INFRIQA_DEPLOY_WEBHOOK_URL` or `INFRIQA_DEPLOY_TOKEN` secrets provisioned.
  3. No local Docker daemon installed in this Windows environment (`docker` command absent).

## 4. Exact Manual Instructions to Complete Infriqa Deployment
1. **Push Repository to GitHub**:
   ```bash
   git init && git add . && git commit -m "OpsTwin AI production-ready release"
   git remote add origin https://github.com/<your-org>/opstwin-ai.git
   git push -u origin main
   ```
2. **Connect Repository in Infriqa Studio**:
   - Sign in at `https://infriqa.ai`, install the scoped Infriqa GitHub App on your repository, and let Infriqa AST inspection detect `backend/Dockerfile`, `frontend/Dockerfile`, `lab_services/Dockerfile`, and `docker-compose.yml`.
3. **Provision Managed PostgreSQL & Configure Secrets**:
   - Provision PostgreSQL 16 and set `DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/opstwin`.
   - Set `ENVIRONMENT=production`, `ALLOW_DEMO_SEED=false`, a 64-character `JWT_SECRET_KEY`, and explicit HTTPS `CORS_ORIGINS`.
   - Optionally set `AI_PROVIDER=gemini` + `GEMINI_API_KEY` (or `openai_compatible` + `OPENAI_API_KEY`).
   - Set frontend build args `NEXT_PUBLIC_API_URL` and `NEXT_PUBLIC_WS_URL` to your deployed HTTPS/WSS backend domain.
4. **Approve & Launch Blueprint**:
   - Review Infriqa's pre-flight network, port, healthcheck (`/health`, `/ready`), and worker check, then approve the rollout.
   - Configure GitHub Actions `production` environment reviewers and secrets (`INFRIQA_DEPLOY_WEBHOOK_URL`, `INFRIQA_DEPLOY_TOKEN`, `PRODUCTION_API_URL`, `PRODUCTION_WEB_URL`) to enable `.github/workflows/deploy.yml`.
