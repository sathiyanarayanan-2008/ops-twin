# Deployment Verification Report (`docs/DEPLOYMENT_VERIFICATION.md`)

**Verification Timestamp (UTC)**: `2026-12-18T05:15:57.125278+00:00`  
**Verified Environment**: Local Staging-Equivalent Production Stack (`127.0.0.1:3000` Next.js Production Server + `127.0.0.1:8000` FastAPI Control Plane + Isolated Lab Services `9101-9103`)  
**Infriqa Cloud Status**: **Not Yet Deployed** (missing Infriqa platform credentials, GitHub remote push, and Docker daemon — see `docs/INFRIQA_DEPLOYMENT.md`).

---

## 1. Real Request Verification Matrix (`scripts/smoke_test.py` & `scripts/run_playwright_audit.py`)

| Check | Endpoint / Method | Result | Evidence |
| :--- | :--- | :---: | :--- |
| Public Frontend Accessibility | `GET http://127.0.0.1:3000/` | `HTTP 200` | `evidence/deployment/deployment_smoke_results.json` |
| Backend Health Endpoint | `GET /health` | `200 {"status": "healthy"}` | `evidence/deployment/deployment_smoke_results.json` |
| Backend Readiness & DB Check | `GET /ready` | `200 {"ready": true, "database": "connected"}` | `evidence/deployment/deployment_smoke_results.json` |
| Auth Capabilities & Login | `GET /api/v1/auth/capabilities` + `POST /api/v1/auth/login` | `200` + JWT issued | `evidence/deployment/deployment_smoke_results.json` |
| Live Monitoring Poll | `POST /api/v1/monitoring/projects/1/poll` | `4` services polled concurrently | `evidence/deployment/deployment_smoke_results.json` |
| Digital Twin Graph | `GET /api/v1/twin/projects/1/graph` | `4` nodes + config edges | `evidence/deployment/deployment_smoke_results.json` |
| 6-Agent Investigation | `POST /api/v1/incidents/{id}/investigate` | `6` schema-validated runs (`deterministic_rules`) | `evidence/deployment/deployment_smoke_results.json` |
| Prometheus Metrics Export | `GET /metrics` | All 8 core metric families verified | `evidence/monitoring/prometheus_metrics_sample.txt` |
| WebSocket Real-Time Updates | `WS /ws/1?token=...` | Connected in Chromium & Pytest | `evidence/tests/playwright_test_output.txt` |
| Failure Simulation & Human Recovery | `latency_delay` & `http_503` experiments | Both auto-incident, blocked `403`, verified recovery | `evidence/incidents/experiment_*_results.json` |
| Operational Evidence Exports | `GET /export/json` & `/export/csv` | Downloaded & CWE-1236 sanitized | `evidence/incidents/operational_evidence_export.*` |
| Responsive UI & Console Errors | Chromium `1440x900` & `390x844` | `2/2` Playwright tests passed, `0` console errors | `evidence/screenshots/*.png` |
