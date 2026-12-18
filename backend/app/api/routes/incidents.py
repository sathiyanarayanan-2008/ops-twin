"""Incident management and 6-agent AI investigation routes."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_authorized_project, get_authorized_service, get_current_user, require_roles
from app.db.models import AgentRun, Incident, InvestigationEvidence, Project, User
from app.db.session import get_db
from app.schemas import AgentRunOut, IncidentCreateRequest, IncidentOut
from app.services.agents import run_multi_agent_investigation

router = APIRouter(prefix="/api/v1/incidents", tags=["Incidents & AI Agents"])


@router.get("/projects/{project_id}", response_model=list[IncidentOut])
def list_incidents(
    project: Project = Depends(get_authorized_project),
    status_filter: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[IncidentOut]:
    stmt = select(Incident).where(Incident.project_id == project.id)
    if status_filter:
        stmt = stmt.where(Incident.status == status_filter)
    rows = list(db.scalars(stmt.order_by(desc(Incident.opened_at)).limit(100)))
    return [IncidentOut.model_validate(r) for r in rows]


@router.post("/projects/{project_id}", response_model=IncidentOut, status_code=status.HTTP_201_CREATED)
def create_incident(
    project_id: int,
    req: IncidentCreateRequest,
    user: User = Depends(require_roles("admin", "operator")),
    db: Session = Depends(get_db),
) -> IncidentOut:
    project = get_authorized_project(project_id, user, db)
    svc = get_authorized_service(req.service_id, user, db)
    if svc.project_id != project.id:
        raise HTTPException(status_code=400, detail="Service does not belong to project")

    inc = Incident(
        project_id=project.id,
        service_id=svc.id,
        title=req.title,
        severity=req.severity,
        status="open",
        summary=req.summary or f"Incident opened for {svc.name}",
        is_simulation_related=req.is_simulation_related,
    )
    db.add(inc)
    db.commit()
    db.refresh(inc)
    return IncidentOut.model_validate(inc)


@router.get("/{incident_id}", response_model=dict)
def get_incident_detail(
    incident_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    inc = db.get(Incident, incident_id)
    if inc is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    get_authorized_project(inc.project_id, user, db)

    runs = list(
        db.scalars(
            select(AgentRun).where(AgentRun.incident_id == inc.id).order_by(AgentRun.id)
        )
    )
    evidence = list(
        db.scalars(
            select(InvestigationEvidence)
            .where(InvestigationEvidence.incident_id == inc.id)
            .order_by(desc(InvestigationEvidence.created_at))
        )
    )
    return {
        "incident": IncidentOut.model_validate(inc).model_dump(),
        "agent_runs": [AgentRunOut.model_validate(r).model_dump() for r in runs],
        "evidence": [
            {
                "id": e.id,
                "evidence_type": e.evidence_type,
                "title": e.title,
                "payload": e.payload_json,
                "created_at": e.created_at.isoformat(),
            }
            for e in evidence
        ],
    }


@router.post("/{incident_id}/investigate")
async def investigate_incident(
    incident_id: int,
    force: bool = Query(default=False),
    user: User = Depends(require_roles("admin", "operator")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    inc = db.get(Incident, incident_id)
    if inc is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    get_authorized_project(inc.project_id, user, db)

    result = await run_multi_agent_investigation(db, inc, force=force)
    return {
        "incident": IncidentOut.model_validate(result["incident"]).model_dump(),
        "agent_runs": [AgentRunOut.model_validate(r).model_dump() for r in result["agent_runs"]],
        "ai_configured": result["ai_configured"],
        "cached": result.get("cached", False),
        "mode_notice": result["mode_notice"],
    }


@router.post("/{incident_id}/resolve", response_model=IncidentOut)
def resolve_incident(
    incident_id: int,
    user: User = Depends(require_roles("admin", "operator")),
    db: Session = Depends(get_db),
) -> IncidentOut:
    inc = db.get(Incident, incident_id)
    if inc is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    get_authorized_project(inc.project_id, user, db)
    inc.status = "resolved"
    inc.resolved_at = datetime.now(UTC)
    db.commit()
    db.refresh(inc)
    return IncidentOut.model_validate(inc)
