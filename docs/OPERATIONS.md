# Operations Runbook (`docs/OPERATIONS.md`)

## Routine Health & Telemetry Verification
1. Check API liveness: `GET /health` -> `200 {"status": "healthy"}`.
2. Check database readiness: `GET /ready` -> `200 {"ready": true, "database": "connected"}`.
3. Scrape Prometheus metrics: `GET /metrics`.
4. Confirm worker process (`python -m app.worker`) is running to maintain continuous polling, MAD anomaly sweeps, and expired simulation cleanup.

## Handling Alerts & Incidents
1. Inspect open alerts in the **Notification Center** or `/monitoring`.
2. If an alert correlates with a service degradation, open or inspect the incident on `/incidents` and run **6-Agent Investigation** (`/investigations`).
3. Review `execution_mode`:
   - `llm_gemini` / `llm_openai`: LLM-backed structured diagnosis.
   - `deterministic_rules`: Rule-based fallback when LLM keys are unconfigured.

## Safe Recovery Procedure
1. Review the Recovery Agent recommendation and blast radius in the Digital Twin (`/twin`).
2. Submit a proposal on `/recovery` with an explicit **rollback plan**.
3. An authorized `operator` or `admin` must explicitly click **Approve** before execution.
4. Click **Execute & Verify**; confirm `verification_passed == true` in the post-check snapshot.
5. Export the incident evidence bundle (JSON/CSV/Print) from `/evidence`.
