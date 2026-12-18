"""Health, readiness, and Prometheus metrics endpoints."""

import os
import time
from datetime import UTC, datetime

import psutil
from fastapi import APIRouter, Depends, Response
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.telemetry import DATABASE_CONNECTED_GAUGE, DEPLOYMENT_HEALTH_GAUGE, render_prometheus_metrics
from app.db.session import get_db

router = APIRouter(tags=["Health & Telemetry"])
_START_TIME = time.monotonic()
_PROC = psutil.Process(os.getpid())
_PROC.cpu_percent(interval=None)


@router.get("/health")
def health_check() -> dict[str, object]:
    return {
        "status": "healthy",
        "service": "opstwin-control-api",
        "uptime_seconds": round(time.monotonic() - _START_TIME, 1),
        "timestamp": datetime.now(UTC).isoformat(),
    }


@router.get("/ready")
def readiness_check(db: Session = Depends(get_db)) -> dict[str, object]:
    settings = get_settings()
    try:
        db.execute(text("SELECT 1"))
        DATABASE_CONNECTED_GAUGE.set(1.0)
        DEPLOYMENT_HEALTH_GAUGE.labels(version=settings.app_version, environment=settings.environment).set(1.0)
        return {"ready": True, "database": "connected", "timestamp": datetime.now(UTC).isoformat()}
    except Exception:
        DATABASE_CONNECTED_GAUGE.set(0.0)
        DEPLOYMENT_HEALTH_GAUGE.labels(version=settings.app_version, environment=settings.environment).set(0.0)
        raise


@router.get("/health/telemetry-summary")
def self_telemetry_summary() -> dict[str, object]:
    return {
        "service": "opstwin-control-api",
        "is_up": True,
        "error_rate_pct": 0.0,
        "cpu_pct": round(_PROC.cpu_percent(interval=None), 2),
        "memory_mb": round(_PROC.memory_info().rss / (1024 * 1024), 2),
        "uptime_seconds": round(time.monotonic() - _START_TIME, 1),
    }


@router.get("/metrics")
def prometheus_metrics() -> Response:
    content, media_type = render_prometheus_metrics()
    return Response(content=content, media_type=media_type)
