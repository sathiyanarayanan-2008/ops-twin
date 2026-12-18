"""Infrastructure Digital Twin routes."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_authorized_project, get_current_user
from app.db.models import Project, Service, ServiceDependency, User
from app.db.session import get_db
from app.services.twin import build_digital_twin_graph, compute_failure_propagation

router = APIRouter(prefix="/api/v1/twin", tags=["Digital Twin"])


@router.get("/projects/{project_id}/graph")
def get_twin_graph(
    project: Project = Depends(get_authorized_project),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return build_digital_twin_graph(db, project.id)


@router.get("/projects/{project_id}/propagate")
def simulate_propagation(
    project_id: int,
    origin_service_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    project = get_authorized_project(project_id, user, db)
    services = list(db.scalars(select(Service).where(Service.project_id == project.id)))
    deps = list(db.scalars(select(ServiceDependency).where(ServiceDependency.project_id == project.id)))
    return compute_failure_propagation(services, deps, origin_service_id=origin_service_id)
