# CI/CD Pipeline & Rollback Guide (`docs/CI_CD.md`)

## 1. Continuous Integration (`.github/workflows/ci.yml`)
Triggered on every `push` and `pull_request` to `main`/`master`:
1. **`backend-checks`**:
   - Installs Python 3.12 dependencies (`backend/requirements.txt`) + `pip-audit`
   - Runs `ruff check app tests` and `mypy app`
   - Runs `python scripts/security_check.py` (secret & dangerous shell scan)
   - Runs `pip-audit -r backend/requirements.txt`
   - Runs `pytest -v` (15 integration, AI resilience, and security tests)
2. **`frontend-checks`**:
   - Installs Node 22 dependencies (`npm ci`)
   - Runs `npm run lint`, `npm run typecheck`, `npm test` (Vitest)
   - Runs `npm audit --audit-level=high`
   - Verifies production build (`npm run build`)
3. **`container-and-config-validation`**:
   - Validates `docker-compose.yml` and `docker-compose.prod.yml` schemas via `docker compose config -q`
   - Builds all Docker images via `docker compose build`

## 2. Deployment Workflow (`.github/workflows/deploy.yml`)
Manual `workflow_dispatch` selecting `staging` or `production`:
- **`pre-deploy-validation`**: Re-runs `scripts/security_check.py` and Compose config validation.
- **`deploy-staging`**: Triggers `INFRIQA_DEPLOY_WEBHOOK_URL` (fails explicitly with setup instructions if unconfigured) and executes post-deployment HTTP smoke tests (`/health`, `/ready`, `/metrics`, frontend `/`).
- **`deploy-production`**: Protected by GitHub `environment: production` **requiring manual reviewer approval** before triggering deployment and verifying `opstwin_database_connected 1.0` in `/metrics`.

## 3. Rollback Procedure
1. **Application Rollback**: Re-run `.github/workflows/deploy.yml` from the last known-good commit SHA (or restore previous container image tag in Infriqa Studio) and confirm `/ready` returns `200`.
2. **Database Migration Rollback**:
   ```bash
   cd backend
   alembic downgrade -1
   ```
   Or restore a pre-deploy logical snapshot via `scripts/restore_postgres.sh` (see `docs/DISASTER_RECOVERY.md`).
