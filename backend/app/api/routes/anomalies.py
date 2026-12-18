"""Anomaly detection routes."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_authorized_project, require_roles
from app.db.models import Alert, Project, User
from app.db.session import get_db
from app.schemas import AlertOut
from app.services.anomaly import run_project_anomaly_sweep

router = APIRouter(prefix="/api/v1/anomalies", tags=["Anomaly Detection"])


@router.post("/projects/{project_id}/detect")
async def run_anomaly_detection(
    project_id: int,
    user: User = Depends(require_roles("admin", "operator")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    project = get_authorized_project(project_id, user, db)
    results = await run_project_anomaly_sweep(db, project.id)
    return {"project_id": project.id, "services_analyzed": len(results), "results": results}


@router.get("/projects/{project_id}", response_model=list[AlertOut])
def list_anomaly_alerts(
    project: Project = Depends(get_authorized_project),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[AlertOut]:
    rows = list(
        db.scalars(
            select(Alert)
            .where(Alert.project_id == project.id, Alert.alert_type == "anomaly")
            .order_by(desc(Alert.created_at))
            .limit(limit)
        )
    )
    return [AlertOut.model_validate(r) for r in rows]
