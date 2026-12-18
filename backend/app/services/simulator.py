"""Failure Simulation Lab service (Module 5) - strictly restricted to allowlisted lab services."""

from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urlparse

import httpx
from fastapi import HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import validate_service_url
from app.core.telemetry import SIMULATIONS_RUN_TOTAL
from app.db.models import AuditLog, MetricSample, Service, SimulationRun, User
from app.services.monitor import poll_single_service
from app.services.ws_manager import ws_manager


def _assert_lab_target_allowed(svc: Service) -> str:
    settings = get_settings()
    if not svc.is_lab_service or not svc.simulation_allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Service '{svc.slug}' is not an allowlisted lab service. Failure injection is blocked.",
        )
    safe_base = validate_service_url(svc.base_url, allow_lab_hosts=True)
    host = (urlparse(safe_base).hostname or "").lower()
    if host not in settings.lab_allowlist:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Host '{host}' is outside LAB_ALLOWLIST_HOSTS.",
        )
    return safe_base


def _sample_to_snapshot(sample: MetricSample) -> dict[str, Any]:
    return {
        "timestamp": sample.recorded_at.isoformat(),
        "is_up": sample.is_up,
        "http_status": sample.http_status,
        "latency_ms": sample.latency_ms,
        "error_rate_pct": sample.error_rate_pct,
        "throughput_rps": sample.throughput_rps,
        "cpu_pct": sample.cpu_pct,
        "memory_mb": sample.memory_mb,
    }


async def start_simulation(
    db: Session,
    svc: Service,
    user: User,
    fault_type: str,
    intensity: float,
    duration_seconds: int,
    notes: str = "",
) -> SimulationRun:
    settings = get_settings()
    safe_base = _assert_lab_target_allowed(svc)
    bounded_duration = min(duration_seconds, settings.simulation_max_duration_seconds)

    # 1. Capture baseline telemetry before fault injection
    baseline_sample = await poll_single_service(db, svc, source="simulation_baseline")
    baseline_snap = _sample_to_snapshot(baseline_sample)

    # 2. Inject bounded fault into isolated lab service
    async with httpx.AsyncClient(timeout=4.0, trust_env=False) as client:
        try:
            resp = await client.post(
                f"{safe_base}/_fault/inject",
                json={
                    "fault_type": fault_type,
                    "intensity": intensity,
                    "duration_seconds": bounded_duration,
                },
            )
            resp.raise_for_status()
        except httpx.RequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Could not reach lab service '{svc.slug}' to inject fault: {exc}",
            ) from exc

    now = datetime.now(UTC)
    # 3. Measure immediate during-failure state
    during_sample = await poll_single_service(db, svc, source="simulation_during")
    during_snap = _sample_to_snapshot(during_sample)

    sim = SimulationRun(
        project_id=svc.project_id,
        service_id=svc.id,
        triggered_by=user.id,
        fault_type=fault_type,
        intensity=intensity,
        duration_seconds=bounded_duration,
        status="active",
        started_at=now,
        expires_at=now + timedelta(seconds=bounded_duration),
        baseline_snapshot_json=baseline_snap,
        during_snapshot_json=during_snap,
        notes=notes or f"Controlled {fault_type} simulation on {svc.slug}",
    )
    db.add(sim)
    db.add(
        AuditLog(
            organization_id=user.organization_id,
            user_id=user.id,
            action="simulation.start",
            resource_type="service",
            resource_id=str(svc.id),
            outcome="success",
            details_json={"fault_type": fault_type, "duration_seconds": bounded_duration, "intensity": intensity},
        )
    )
    SIMULATIONS_RUN_TOTAL.labels(fault_type=fault_type).inc()
    db.commit()
    db.refresh(sim)

    await ws_manager.broadcast(
        svc.project_id,
        "simulation_started",
        {"simulation_id": sim.id, "service_slug": svc.slug, "fault_type": fault_type, "expires_at": sim.expires_at.isoformat()},
    )
    return sim


async def stop_simulation(db: Session, sim: SimulationRun, user: User | None = None, reason: str = "manual_stop") -> SimulationRun:
    svc = db.get(Service, sim.service_id)
    if svc is None:
        raise HTTPException(status_code=404, detail="Target service not found")
    safe_base = _assert_lab_target_allowed(svc)

    async with httpx.AsyncClient(timeout=4.0, trust_env=False) as client:
        try:
            await client.post(f"{safe_base}/_fault/clear")
        except httpx.RequestError:
            pass

    post_sample = await poll_single_service(db, svc, source="simulation_post_recovery")
    sim.status = "expired" if reason == "auto_expired" else "stopped"
    sim.ended_at = datetime.now(UTC)
    sim.post_recovery_snapshot_json = _sample_to_snapshot(post_sample)

    if user is not None:
        db.add(
            AuditLog(
                organization_id=user.organization_id,
                user_id=user.id,
                action="simulation.stop",
                resource_type="simulation_run",
                resource_id=str(sim.id),
                outcome="success",
                details_json={"reason": reason, "service_slug": svc.slug},
            )
        )
    db.commit()
    db.refresh(sim)

    await ws_manager.broadcast(
        svc.project_id,
        "simulation_stopped",
        {"simulation_id": sim.id, "service_slug": svc.slug, "status": sim.status},
    )
    return sim


async def cleanup_expired_simulations(db: Session) -> int:
    """Automatically stop and clean up simulations past their defined duration."""
    now = datetime.now(UTC)
    expired = list(
        db.scalars(
            select(SimulationRun)
            .where(SimulationRun.status == "active", SimulationRun.expires_at <= now)
            .order_by(desc(SimulationRun.started_at))
        )
    )
    cleaned = 0
    for sim in expired:
        await stop_simulation(db, sim, user=None, reason="auto_expired")
        cleaned += 1
    return cleaned
