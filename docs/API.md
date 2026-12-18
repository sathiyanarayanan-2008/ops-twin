# API Reference (`docs/API.md`)

Interactive OpenAPI documentation is served live at `/docs` and `/redoc` when the FastAPI backend is running.

## Health & Observability
- `GET /health` — Control-plane liveness probe
- `GET /ready` — Database connectivity readiness probe
- `GET /metrics` — Prometheus exposition format metrics

## Authentication & RBAC (`/api/v1/auth`)
- `POST /api/v1/auth/register` — Register user (optionally creating a new tenant organization)
- `POST /api/v1/auth/login` — Obtain JWT Bearer token
- `GET /api/v1/auth/me` — Current authenticated user profile
- `GET /api/v1/auth/users` — List organization users (`admin`, `operator`)
- `PATCH /api/v1/auth/users/{id}/role` — Update user role (`admin` only)

## Projects, Services & Twin
- `GET /api/v1/projects` — List tenant projects
- `PATCH /api/v1/projects/{id}/cost-rates` — Update user-supplied vCPU & memory hourly rates
- `GET /api/v1/projects/{id}/services` — List registered services
- `POST /api/v1/projects/{id}/services` — Register external HTTP/HTTPS service (SSRF-validated)
- `PATCH /api/v1/services/{id}/thresholds` — Update latency, error-rate, and CPU thresholds
- `POST /api/v1/projects/{id}/dependencies` — Add service dependency edge
- `GET /api/v1/twin/projects/{id}/graph` — Fetch Digital Twin nodes, edges, and live propagation
- `GET /api/v1/twin/projects/{id}/propagate?origin_service_id=...` — What-if failure propagation

## Monitoring, Anomalies & Incidents
- `GET /api/v1/monitoring/projects/{id}/overview` — Latest status & metrics per service + open alerts
- `POST /api/v1/monitoring/projects/{id}/poll` — Trigger live HTTP poll across project services
- `GET /api/v1/monitoring/services/{id}/samples` — Historical telemetry samples
- `POST /api/v1/anomalies/projects/{id}/detect` — Run MAD z-score anomaly sweep
- `GET/POST /api/v1/incidents/projects/{id}` — List or open incidents
- `POST /api/v1/incidents/{id}/investigate` — Run 6-agent investigation pipeline
- `POST /api/v1/incidents/{id}/resolve` — Mark incident resolved

## Simulation Lab, Recovery, Analytics & Evidence
- `GET /api/v1/simulations/scenarios` — Bounded fault scenarios
- `POST /api/v1/simulations/projects/{id}/start` — Inject bounded fault on allowlisted lab service
- `POST /api/v1/simulations/{id}/stop` — Stop & clear active simulation
- `POST /api/v1/recovery/projects/{id}/propose` — Propose allowlisted remediation
- `POST /api/v1/recovery/approvals/{id}/decide` — Human approve/reject gate
- `POST /api/v1/recovery/approvals/{id}/execute` — Execute approved recovery + verify post-check
- `GET /api/v1/analytics/projects/{id}` — P50/P95/P99 latency, availability, utilization, estimated cost
- `GET /api/v1/evidence/projects/{id}` — Full operational evidence repository
- `POST /api/v1/evidence/projects/{id}/benchmark` — Run repeatable 7-step controlled benchmark
- `GET /api/v1/evidence/projects/{id}/export/json` & `/export/csv` — Downloadable exports
- `WS /ws/{project_id}?token=<jwt>` — Real-time WebSocket stream
