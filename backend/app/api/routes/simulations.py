"""Failure Simulation Lab routes (Module 5)."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_authorized_project, get_authorized_service, require_roles
from app.db.models import Project, SimulationRun, User
from app.db.session import get_db
from app.schemas import SimulationRunOut, SimulationStartRequest
from app.services.simulator import cleanup_expired_simulations, start_simulation, stop_simulation

router = APIRouter(prefix="/api/v1/simulations", tags=["Failure Simulation Lab"])


@router.get("/scenarios")
def list_scenarios() -> list[dict[str, object]]:
    return [
        {
            "fault_type": "latency_delay",
            "label": "Artificial Response Delay",
            "description": "Injects bounded synthetic response latency (350ms * intensity, max 2.5s) into an isolated lab service.",
            "default_duration_seconds": 45,
        },
        {
            "fault_type": "http_503",
            "label": "Temporary HTTP 503 Responses",
            "description": "Causes the target lab service to return HTTP 503 Service Unavailable for controlled error-rate testing.",
            "default_duration_seconds": 45,
        },
        {
            "fault_type": "unavailable",
            "label": "Test-Service Unavailability",
            "description": "Simulates a full outage on an isolated lab node while preserving control-plane health visibility.",
            "default_duration_seconds": 45,
        },
        {
            "fault_type": "cpu_pressure",
            "label": "Bounded Resource Pressure",
            "description": "Executes bounded SHA-256 compute work (capped at 250ms/request) to test CPU anomaly detection.",
            "default_duration_seconds": 45,
        },
    ]


@router.get("/projects/{project_id}", response_model=list[SimulationRunOut])
async def list_simulations(
    project: Project = Depends(get_authorized_project),
    db: Session = Depends(get_db),
) -> list[SimulationRunOut]:
    await cleanup_expired_simulations(db)
    rows = list(
        db.scalars(
            select(SimulationRun)
            .where(SimulationRun.project_id == project.id)
            .order_by(desc(SimulationRun.started_at))
            .limit(50)
        )
    )
    return [SimulationRunOut.model_validate(r) for r in rows]


@router.post("/projects/{project_id}/start", response_model=SimulationRunOut)
async def trigger_simulation(
    project_id: int,
    req: SimulationStartRequest,
    user: User = Depends(require_roles("admin", "operator")),
    db: Session = Depends(get_db),
) -> SimulationRunOut:
    project = get_authorized_project(project_id, user, db)
    svc = get_authorized_service(req.service_id, user, db)
    if svc.project_id != project.id:
        raise HTTPException(status_code=400, detail="Service does not belong to project")

    sim = await start_simulation(
        db=db,
        svc=svc,
        user=user,
        fault_type=req.fault_type,
        intensity=req.intensity,
        duration_seconds=req.duration_seconds,
        notes=req.notes,
    )
    return SimulationRunOut.model_validate(sim)


@router.post("/{simulation_id}/stop", response_model=SimulationRunOut)
async def cancel_simulation(
    simulation_id: int,
    user: User = Depends(require_roles("admin", "operator")),
    db: Session = Depends(get_db),
) -> SimulationRunOut:
    sim = db.get(SimulationRun, simulation_id)
    if sim is None:
        raise HTTPException(status_code=404, detail="Simulation run not found")
    get_authorized_project(sim.project_id, user, db)
    stopped = await stop_simulation(db, sim, user=user, reason="manual_stop")
    return SimulationRunOut.model_validate(stopped)
