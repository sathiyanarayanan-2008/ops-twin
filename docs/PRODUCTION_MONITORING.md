# Production Monitoring & Observability (`docs/PRODUCTION_MONITORING.md`)

## 1. Real Telemetry Endpoints & Scrape Configuration
- **Prometheus Scrape Endpoint**: `GET /metrics` (configured in `infra/prometheus.yml`, 10s interval)
- **OpenTelemetry Collector Config**: `infra/otel-collector-config.yaml` (OTLP gRPC `:4317` / HTTP `:4318`)
- **Health & Readiness**: `GET /health` (process liveness) & `GET /ready` (live `SELECT 1` DB check)
- **Structured Logging**: JSON logs with `timestamp`, `level`, `request_id`, and automatic `redact_secrets()` masking (`backend/app/core/logging.py`).

## 2. Exported Prometheus Metrics (Verified in `evidence/prometheus_metrics_sample.txt`)

| Metric Name | Type | Labels | Purpose |
| :--- | :--- | :--- | :--- |
| `opstwin_http_requests_total` | Counter | `method`, `path`, `status_code` | API request throughput & HTTP error rates |
| `opstwin_http_request_duration_seconds` | Histogram | `method`, `path` | API response latency distribution |
| `opstwin_monitored_service_up` | Gauge | `service_slug`, `environment` | Service availability (`1=up`, `0=down`) |
| `opstwin_monitored_service_latency_ms` | Gauge | `service_slug` | Latest measured HTTP probe latency |
| `opstwin_monitored_service_cpu_pct` | Gauge | `service_slug` | Process CPU utilization % |
| `opstwin_monitored_service_memory_mb` | Gauge | `service_slug` | Process RSS memory MB |
| `opstwin_monitored_service_error_rate_pct` | Gauge | `service_slug` | Measured service error rate % |
| `opstwin_monitored_service_throughput_rps` | Gauge | `service_slug` | Measured service RPS |
| `opstwin_database_connected` | Gauge | — | Database connectivity (`1=connected`, `0=down`) |
| `opstwin_ai_provider_configured` | Gauge | `provider` | External LLM configuration status |
| `opstwin_ai_provider_calls_total` | Counter | `provider`, `outcome` | AI call outcomes (`success`, `fallback_error`, `deterministic_default`) |
| `opstwin_agent_execution_duration_seconds` | Histogram | `agent_name`, `execution_mode` | Per-agent execution duration |
| `opstwin_deployment_healthy` | Gauge | `version`, `environment` | Control-plane deployment health |
| `opstwin_anomalies_detected_total` | Counter | `severity` | Statistical anomaly count |
| `opstwin_simulations_run_total` | Counter | `fault_type` | Lab simulation count |
| `opstwin_recovery_actions_total` | Counter | `action_type`, `outcome` | Recovery actions & verification outcome |
