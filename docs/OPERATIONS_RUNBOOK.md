# Operations Runbook (`docs/OPERATIONS_RUNBOOK.md`)

## 1. Startup & Readiness Verification
- **Docker Compose (Staging)**: `docker compose up -d --build`
- **Docker Compose (Production)**: `docker compose -f docker-compose.yml -f docker-compose.prod.yml --profile monitoring up -d --build`
- **Verify Liveness & Readiness**:
  ```bash
  curl -fsS http://127.0.0.1:8000/health
  curl -fsS http://127.0.0.1:8000/ready
  curl -fsS http://127.0.0.1:8000/metrics | head -n 30
  ```

## 2. Production Secret & Config Policy
- `ENVIRONMENT=production` enforces non-default `JWT_SECRET_KEY`, disallows wildcard `*` in `CORS_ORIGINS`, and sets `ALLOW_DEMO_SEED=false` (hiding demo quick-fill buttons and disabling demo account seeding).
- Register the initial production admin user via `POST /api/v1/auth/register` with a unique `organization_name`.

## 3. Incident Response & Human-Gated Recovery SOP
1. Inspect alerts in Notification Center or `/monitoring`, and inspect topology blast radius on `/twin`.
2. Verify any auto-created incident on `/incidents` and inspect the 6-agent outputs on `/investigations` (confirming `execution_mode` and `error_message` if LLM fallback occurred).
3. Submit a remediation proposal on `/recovery` with an explicit rollback plan.
4. Obtain authorized operator/admin approval (`Approve`), execute (`Execute & Verify`), and confirm `verification_passed == true`.
5. Export incident evidence (JSON/CSV/Print) on `/evidence`.

## 4. Emergency Simulation Termination
If a lab fault must be cleared immediately outside the UI, call `POST /api/v1/simulations/{id}/stop` or restart the isolated lab container; expired simulations are auto-cleaned by `app.worker` and `list_simulations`.
