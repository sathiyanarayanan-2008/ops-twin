"""Prometheus metrics and OpenTelemetry instrumentation."""

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import ConsoleSpanExporter, SimpleSpanProcessor
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

from app.core.config import get_settings

HTTP_REQUESTS_TOTAL = Counter(
    "opstwin_http_requests_total",
    "Total HTTP requests handled by OpsTwin backend",
    ["method", "path", "status_code"],
)

HTTP_REQUEST_DURATION = Histogram(
    "opstwin_http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "path"],
)

SERVICE_UP_GAUGE = Gauge(
    "opstwin_monitored_service_up",
    "Current availability status (1=up, 0=down) for monitored services",
    ["service_slug", "environment"],
)

SERVICE_LATENCY_GAUGE = Gauge(
    "opstwin_monitored_service_latency_ms",
    "Latest measured HTTP latency in milliseconds",
    ["service_slug"],
)

SERVICE_CPU_GAUGE = Gauge(
    "opstwin_monitored_service_cpu_pct",
    "Latest measured CPU utilization percentage",
    ["service_slug"],
)

SERVICE_MEMORY_GAUGE = Gauge(
    "opstwin_monitored_service_memory_mb",
    "Latest measured RSS memory consumption in MB",
    ["service_slug"],
)

SERVICE_ERROR_RATE_GAUGE = Gauge(
    "opstwin_monitored_service_error_rate_pct",
    "Latest measured HTTP error rate percentage",
    ["service_slug"],
)

SERVICE_THROUGHPUT_GAUGE = Gauge(
    "opstwin_monitored_service_throughput_rps",
    "Latest measured request throughput in requests/second",
    ["service_slug"],
)

DATABASE_CONNECTED_GAUGE = Gauge(
    "opstwin_database_connected",
    "Database connectivity health (1=connected, 0=disconnected)",
)

AI_PROVIDER_AVAILABLE_GAUGE = Gauge(
    "opstwin_ai_provider_configured",
    "Whether external AI provider credentials are configured (1=yes, 0=deterministic fallback)",
    ["provider"],
)

AI_PROVIDER_CALLS_TOTAL = Counter(
    "opstwin_ai_provider_calls_total",
    "Total AI investigation calls by provider and outcome",
    ["provider", "outcome"],
)

AGENT_DURATION_HISTOGRAM = Histogram(
    "opstwin_agent_execution_duration_seconds",
    "Execution duration of individual specialized investigation agents",
    ["agent_name", "execution_mode"],
)

DEPLOYMENT_HEALTH_GAUGE = Gauge(
    "opstwin_deployment_healthy",
    "Control-plane deployment health status (1=healthy, 0=unhealthy)",
    ["version", "environment"],
)

ANOMALIES_DETECTED_TOTAL = Counter(
    "opstwin_anomalies_detected_total",
    "Total statistical anomalies detected",
    ["severity"],
)

SIMULATIONS_RUN_TOTAL = Counter(
    "opstwin_simulations_run_total",
    "Total controlled failure simulations executed",
    ["fault_type"],
)

RECOVERY_ACTIONS_TOTAL = Counter(
    "opstwin_recovery_actions_total",
    "Total recovery actions executed",
    ["action_type", "outcome"],
)


def setup_telemetry() -> trace.Tracer:
    settings = get_settings()
    resource = Resource.create(
        {"service.name": settings.otel_service_name, "service.version": settings.app_version}
    )
    provider = TracerProvider(resource=resource)
    if settings.environment == "development" and settings.otel_exporter_otlp_endpoint == "console":
        provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
    trace.set_tracer_provider(provider)

    AI_PROVIDER_AVAILABLE_GAUGE.labels(provider=settings.ai_provider).set(1.0 if settings.ai_configured else 0.0)
    DEPLOYMENT_HEALTH_GAUGE.labels(version=settings.app_version, environment=settings.environment).set(1.0)
    return trace.get_tracer("opstwin.backend")


def render_prometheus_metrics() -> tuple[bytes, str]:
    return generate_latest(), CONTENT_TYPE_LATEST
