"""Live monitoring, polling, historical telemetry, and alert routes."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.api.deps import get_authorized_project, get_authorized_service, get_current_user, require_roles
from app.db.models import Alert, MetricSample, Project, Service, User
from app.db.session import get_db
from app.schemas import AlertOut, MetricSampleOut
from app.services.monitor import poll_project_services

router = APIRouter(prefix="/api/v1/monitoring", tags=["Monitoring"])


@router.get("/projects/{project_id}/overview")
def monitoring_overview(
    project: Project = Depends(get_authorized_project),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    services = list(db.scalars(select(Service).where(Service.project_id == project.id).order_by(Service.id)))
    service_ids = [s.id for s in services]
    latest_by_service: dict[int, MetricSample] = {}
    if service_ids:
        max_id_subq = (
            select(func.max(MetricSample.id).label("max_id"))
            .where(MetricSample.service_id.in_(service_ids))
            .group_by(MetricSample.service_id)
            .subquery()
        )
        for sample in db.scalars(select(MetricSample).where(MetricSample.id.in_(select(max_id_subq.c.max_id)))):
            latest_by_service[sample.service_id] = sample

    items = []
    for svc in services:
        latest = latest_by_service.get(svc.id)
        items.append(
            {
                "service": {
                    "id": svc.id,
                    "name": svc.name,
                    "slug": svc.slug,
                    "service_type": svc.service_type,
                    "status": svc.status,
                    "is_lab_service": svc.is_lab_service,
                    "latency_threshold_ms": svc.latency_threshold_ms,
                    "error_rate_threshold_pct": svc.error_rate_threshold_pct,
                    "cpu_threshold_pct": svc.cpu_threshold_pct,
                    "last_checked_at": svc.last_checked_at.isoformat() if svc.last_checked_at else None,
                },
                "latest_sample": MetricSampleOut.model_validate(latest).model_dump() if latest else None,
            }
        )

    open_alerts = list(
        db.scalars(
            select(Alert)
            .where(Alert.project_id == project.id, Alert.status == "open")
            .order_by(desc(Alert.created_at))
        )
    )
    return {
        "project_id": project.id,
        "services": items,
        "open_alerts_count": len(open_alerts),
        "open_alerts": [AlertOut.model_validate(a).model_dump() for a in open_alerts],
    }


@router.post("/projects/{project_id}/poll")
async def trigger_poll(
    project_id: int,
    user: User = Depends(require_roles("admin", "operator", "viewer")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    project = get_authorized_project(project_id, user, db)
    samples = await poll_project_services(db, project.id, source="manual_poll")
    return {
        "polled_count": len(samples),
        "samples": [MetricSampleOut.model_validate(s).model_dump() for s in samples],
    }


@router.get("/services/{service_id}/samples", response_model=list[MetricSampleOut])
def service_samples(
    service_id: int,
    limit: int = Query(default=60, ge=1, le=500),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[MetricSampleOut]:
    svc = get_authorized_service(service_id, user, db)
    rows = list(
        db.scalars(
            select(MetricSample)
            .where(MetricSample.service_id == svc.id)
            .order_by(desc(MetricSample.recorded_at), desc(MetricSample.id))
            .limit(limit)
        )
    )
    rows.reverse()
    return [MetricSampleOut.model_validate(r) for r in rows]


@router.get("/projects/{project_id}/alerts", response_model=list[AlertOut])
def list_alerts(
    project: Project = Depends(get_authorized_project),
    status_filter: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[AlertOut]:
    stmt = select(Alert).where(Alert.project_id == project.id)
    if status_filter:
        stmt = stmt.where(Alert.status == status_filter)
    rows = list(db.scalars(stmt.order_by(desc(Alert.created_at)).limit(100)))
    return [AlertOut.model_validate(r) for r in rows]


@router.post("/alerts/{alert_id}/acknowledge", response_model=AlertOut)
def acknowledge_alert(
    alert_id: int,
    user: User = Depends(require_roles("admin", "operator")),
    db: Session = Depends(get_db),
) -> AlertOut:
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    get_authorized_project(alert.project_id, user, db)
    alert.status = "acknowledged"
    alert.acknowledged_by = user.id
    db.commit()
    db.refresh(alert)
    return AlertOut.model_validate(alert)


@router.post("/alerts/{alert_id}/resolve", response_model=AlertOut)
def resolve_alert(
    alert_id: int,
    user: User = Depends(require_roles("admin", "operator")),
    db: Session = Depends(get_db),
) -> AlertOut:
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    get_authorized_project(alert.project_id, user, db)
    alert.status = "resolved"
    alert.resolved_at = datetime.now(UTC)
    db.commit()
    db.refresh(alert)
    return AlertOut.model_validate(alert)
