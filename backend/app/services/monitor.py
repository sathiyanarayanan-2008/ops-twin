"""Live HTTP infrastructure monitoring service (Module 1)."""

import asyncio
import logging
import time
from datetime import UTC, datetime
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import sanitize_untrusted_text, validate_service_url
from app.core.telemetry import (
    SERVICE_CPU_GAUGE,
    SERVICE_ERROR_RATE_GAUGE,
    SERVICE_LATENCY_GAUGE,
    SERVICE_MEMORY_GAUGE,
    SERVICE_THROUGHPUT_GAUGE,
    SERVICE_UP_GAUGE,
)
from app.db.models import Alert, MetricSample, Service
from app.services.ws_manager import ws_manager

logger = logging.getLogger(__name__)


def _derive_service_status(
    svc: Service,
    is_up: bool,
    latency_ms: float | None,
    error_rate_pct: float | None,
    cpu_pct: float | None,
) -> str:
    if not is_up:
        return "down"
    if (
        (latency_ms is not None and latency_ms > svc.latency_threshold_ms)
        or (error_rate_pct is not None and error_rate_pct > svc.error_rate_threshold_pct)
        or (cpu_pct is not None and cpu_pct > svc.cpu_threshold_pct)
    ):
        return "degraded"
    return "healthy"


async def _probe_service_http(client: httpx.AsyncClient, svc: Service) -> dict[str, Any]:
    """Perform HTTP /health and /metrics probes for a single service using a shared client."""
    safe_base = validate_service_url(svc.base_url, allow_lab_hosts=True)
    health_url = f"{safe_base}{svc.health_endpoint}"
    metrics_url = f"{safe_base}{svc.metrics_endpoint}"

    is_up = False
    http_status: int | None = None
    latency_ms: float | None = None
    error_rate_pct: float | None = None
    throughput_rps: float | None = None
    cpu_pct: float | None = None
    memory_mb: float | None = None
    uptime_seconds: float | None = None
    raw_error: str | None = None

    t0 = time.perf_counter()
    try:
        health_resp = await client.get(health_url, headers={"X-OpsTwin-Probe": "1"})
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        http_status = health_resp.status_code
        is_up = 200 <= health_resp.status_code < 400
        if not is_up:
            raw_error = sanitize_untrusted_text(f"HTTP {health_resp.status_code}: {health_resp.text}", 300)
            error_rate_pct = 100.0
    except httpx.RequestError as exc:
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        is_up = False
        raw_error = sanitize_untrusted_text(f"Connection error: {exc}", 300)
        error_rate_pct = 100.0

    # Query JSON metrics endpoint if available (do not fabricate missing fields)
    try:
        m_resp = await client.get(metrics_url)
        if m_resp.status_code == 200:
            ctype = m_resp.headers.get("content-type", "")
            if "application/json" in ctype:
                payload: dict[str, Any] = m_resp.json()
                if isinstance(payload.get("error_rate_pct"), int | float):
                    error_rate_pct = float(payload["error_rate_pct"])
                if isinstance(payload.get("throughput_rps"), int | float):
                    throughput_rps = float(payload["throughput_rps"])
                if isinstance(payload.get("cpu_pct"), int | float):
                    cpu_pct = float(payload["cpu_pct"])
                if isinstance(payload.get("memory_mb"), int | float):
                    memory_mb = float(payload["memory_mb"])
                if isinstance(payload.get("uptime_seconds"), int | float):
                    uptime_seconds = float(payload["uptime_seconds"])
                if isinstance(payload.get("latency_avg_ms"), int | float) and latency_ms is None:
                    latency_ms = float(payload["latency_avg_ms"])
                if "is_up" in payload and not payload["is_up"]:
                    is_up = False
    except Exception:
        pass

    if is_up and error_rate_pct is None:
        error_rate_pct = 0.0

    return {
        "is_up": is_up,
        "http_status": http_status,
        "latency_ms": latency_ms,
        "error_rate_pct": error_rate_pct,
        "throughput_rps": throughput_rps,
        "cpu_pct": cpu_pct,
        "memory_mb": memory_mb,
        "uptime_seconds": uptime_seconds,
        "raw_error": raw_error,
    }


def _persist_probe_result(db: Session, svc: Service, probe: dict[str, Any], source: str) -> tuple[MetricSample, str]:
    now = datetime.now(UTC)
    sample = MetricSample(
        project_id=svc.project_id,
        service_id=svc.id,
        recorded_at=now,
        is_up=probe["is_up"],
        http_status=probe["http_status"],
        latency_ms=probe["latency_ms"],
        error_rate_pct=probe["error_rate_pct"],
        throughput_rps=probe["throughput_rps"],
        cpu_pct=probe["cpu_pct"],
        memory_mb=probe["memory_mb"],
        uptime_seconds=probe["uptime_seconds"],
        source=source,
        raw_error=probe["raw_error"],
    )
    db.add(sample)

    prev_status = svc.status
    svc.status = _derive_service_status(
        svc, probe["is_up"], probe["latency_ms"], probe["error_rate_pct"], probe["cpu_pct"]
    )
    svc.last_checked_at = now

    SERVICE_UP_GAUGE.labels(service_slug=svc.slug, environment="lab" if svc.is_lab_service else "app").set(
        1.0 if probe["is_up"] else 0.0
    )
    if probe["latency_ms"] is not None:
        SERVICE_LATENCY_GAUGE.labels(service_slug=svc.slug).set(probe["latency_ms"])
    if probe["cpu_pct"] is not None:
        SERVICE_CPU_GAUGE.labels(service_slug=svc.slug).set(probe["cpu_pct"])
    if probe["memory_mb"] is not None:
        SERVICE_MEMORY_GAUGE.labels(service_slug=svc.slug).set(probe["memory_mb"])
    if probe["error_rate_pct"] is not None:
        SERVICE_ERROR_RATE_GAUGE.labels(service_slug=svc.slug).set(probe["error_rate_pct"])
    if probe["throughput_rps"] is not None:
        SERVICE_THROUGHPUT_GAUGE.labels(service_slug=svc.slug).set(probe["throughput_rps"])

    _evaluate_threshold_alerts(db, svc, sample)
    return sample, prev_status


async def poll_single_service(db: Session, svc: Service, source: str = "live_poll") -> MetricSample:
    """
    Poll an authorized registered service's health and metrics endpoints.
    Unavailable metrics are explicitly stored as None (never fabricated as 0).
    """
    timeout = httpx.Timeout(4.5, connect=2.5)
    async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client:
        probe = await _probe_service_http(client, svc)

    sample, prev_status = _persist_probe_result(db, svc, probe, source)
    db.commit()
    db.refresh(sample)
    db.refresh(svc)

    await ws_manager.broadcast(
        svc.project_id,
        "telemetry_sample",
        {
            "service_id": svc.id,
            "service_slug": svc.slug,
            "status": svc.status,
            "previous_status": prev_status,
            "sample": {
                "id": sample.id,
                "recorded_at": sample.recorded_at.isoformat(),
                "is_up": sample.is_up,
                "http_status": sample.http_status,
                "latency_ms": sample.latency_ms,
                "error_rate_pct": sample.error_rate_pct,
                "throughput_rps": sample.throughput_rps,
                "cpu_pct": sample.cpu_pct,
                "memory_mb": sample.memory_mb,
                "uptime_seconds": sample.uptime_seconds,
            },
        },
    )
    return sample


def _evaluate_threshold_alerts(db: Session, svc: Service, sample: MetricSample) -> None:
    """Create or resolve threshold-based monitoring alerts based on real measured samples."""
    checks: list[tuple[str, bool, str, str, float | None, float]] = [
        (
            "availability",
            not sample.is_up,
            "critical",
            f"Service {svc.name} is unavailable",
            0.0 if not sample.is_up else 1.0,
            1.0,
        ),
        (
            "latency_ms",
            sample.latency_ms is not None and sample.latency_ms > svc.latency_threshold_ms,
            "high",
            f"High API latency on {svc.name} ({sample.latency_ms:.1f} ms > {svc.latency_threshold_ms:.0f} ms)"
            if sample.latency_ms is not None
            else "",
            sample.latency_ms,
            svc.latency_threshold_ms,
        ),
        (
            "error_rate_pct",
            sample.error_rate_pct is not None and sample.error_rate_pct > svc.error_rate_threshold_pct,
            "high",
            f"Elevated error rate on {svc.name} ({sample.error_rate_pct:.1f}% > {svc.error_rate_threshold_pct:.1f}%)"
            if sample.error_rate_pct is not None
            else "",
            sample.error_rate_pct,
            svc.error_rate_threshold_pct,
        ),
        (
            "cpu_pct",
            sample.cpu_pct is not None and sample.cpu_pct > svc.cpu_threshold_pct,
            "warning",
            f"High CPU consumption on {svc.name} ({sample.cpu_pct:.1f}% > {svc.cpu_threshold_pct:.1f}%)"
            if sample.cpu_pct is not None
            else "",
            sample.cpu_pct,
            svc.cpu_threshold_pct,
        ),
    ]

    for metric_name, breached, severity, title, observed, threshold in checks:
        open_alert = db.scalar(
            select(Alert).where(
                Alert.service_id == svc.id,
                Alert.alert_type == "threshold",
                Alert.metric_name == metric_name,
                Alert.status == "open",
            )
        )
        if breached and open_alert is None:
            db.add(
                Alert(
                    project_id=svc.project_id,
                    service_id=svc.id,
                    alert_type="threshold",
                    severity=severity,
                    status="open",
                    title=title,
                    description=f"Threshold breached on {svc.slug}: observed {observed} vs threshold {threshold}.",
                    metric_name=metric_name,
                    observed_value=observed,
                    baseline_value=threshold,
                    z_score=None,
                    confidence=1.0,
                    evidence_json={
                        "http_status": sample.http_status,
                        "raw_error": sample.raw_error,
                        "recorded_at": sample.recorded_at.isoformat(),
                    },
                )
            )
        elif not breached and open_alert is not None and sample.is_up:
            open_alert.status = "resolved"
            open_alert.resolved_at = datetime.now(UTC)


async def poll_project_services(db: Session, project_id: int, source: str = "live_poll") -> list[MetricSample]:
    services = list(db.scalars(select(Service).where(Service.project_id == project_id).order_by(Service.id)))
    if not services:
        return []

    timeout = httpx.Timeout(4.5, connect=2.5)
    async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client:
        probes = await asyncio.gather(*(_probe_service_http(client, svc) for svc in services))

    persisted: list[tuple[Service, MetricSample, str]] = []
    for svc, probe in zip(services, probes, strict=True):
        sample, prev_status = _persist_probe_result(db, svc, probe, source)
        persisted.append((svc, sample, prev_status))

    db.commit()
    samples: list[MetricSample] = []
    for svc, sample, prev_status in persisted:
        db.refresh(sample)
        db.refresh(svc)
        samples.append(sample)
        await ws_manager.broadcast(
            svc.project_id,
            "telemetry_sample",
            {
                "service_id": svc.id,
                "service_slug": svc.slug,
                "status": svc.status,
                "previous_status": prev_status,
                "sample": {
                    "id": sample.id,
                    "recorded_at": sample.recorded_at.isoformat(),
                    "is_up": sample.is_up,
                    "http_status": sample.http_status,
                    "latency_ms": sample.latency_ms,
                    "error_rate_pct": sample.error_rate_pct,
                    "throughput_rps": sample.throughput_rps,
                    "cpu_pct": sample.cpu_pct,
                    "memory_mb": sample.memory_mb,
                    "uptime_seconds": sample.uptime_seconds,
                },
            },
        )
    return samples
