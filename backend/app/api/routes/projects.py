"""Projects, registered services (with SSRF protection), and dependencies routes."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import client_ip, get_authorized_project, get_authorized_service, get_current_user, require_roles
from app.core.security import validate_service_url
from app.db.models import AuditLog, Project, Service, ServiceDependency, User
from app.db.session import get_db
from app.schemas import (
    DependencyCreateRequest,
    ProjectOut,
    ServiceCreateRequest,
    ServiceOut,
    ServiceThresholdUpdateRequest,
    UpdateCostRatesRequest,
)

router = APIRouter(prefix="/api/v1", tags=["Projects & Services"])


@router.get("/projects", response_model=list[ProjectOut])
def list_projects(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ProjectOut]:
    projects = list(
        db.scalars(
            select(Project).where(Project.organization_id == user.organization_id).order_by(Project.id)
        )
    )
    return [ProjectOut.model_validate(p) for p in projects]


@router.patch("/projects/{project_id}/cost-rates", response_model=ProjectOut)
def update_cost_rates(
    project_id: int,
    req: UpdateCostRatesRequest,
    request: Request,
    user: User = Depends(require_roles("admin", "operator")),
    db: Session = Depends(get_db),
) -> ProjectOut:
    project = get_authorized_project(project_id, user, db)
    project.cpu_hourly_rate_usd = req.cpu_hourly_rate_usd
    project.mem_gb_hourly_rate_usd = req.mem_gb_hourly_rate_usd
    db.add(
        AuditLog(
            organization_id=user.organization_id,
            user_id=user.id,
            action="project.update_cost_rates",
            resource_type="project",
            resource_id=str(project.id),
            outcome="success",
            ip_address=client_ip(request),
            details_json=req.model_dump(),
        )
    )
    db.commit()
    db.refresh(project)
    return ProjectOut.model_validate(project)


@router.get("/projects/{project_id}/services", response_model=list[ServiceOut])
def list_services(
    project: Project = Depends(get_authorized_project),
    db: Session = Depends(get_db),
) -> list[ServiceOut]:
    services = list(db.scalars(select(Service).where(Service.project_id == project.id).order_by(Service.id)))
    return [ServiceOut.model_validate(s) for s in services]


@router.post("/projects/{project_id}/services", response_model=ServiceOut, status_code=status.HTTP_201_CREATED)
def register_service(
    project_id: int,
    req: ServiceCreateRequest,
    request: Request,
    user: User = Depends(require_roles("admin", "operator")),
    db: Session = Depends(get_db),
) -> ServiceOut:
    project = get_authorized_project(project_id, user, db)
    # Enforce SSRF check — non-lab services cannot target arbitrary private/loopback/metadata IPs
    safe_url = validate_service_url(req.base_url, allow_lab_hosts=False)

    dup = db.scalar(select(Service).where(Service.project_id == project.id, Service.slug == req.slug))
    if dup is not None:
        raise HTTPException(status_code=409, detail="Service slug already exists in project")

    svc = Service(
        project_id=project.id,
        name=req.name,
        slug=req.slug,
        service_type=req.service_type,
        base_url=safe_url,
        health_endpoint=req.health_endpoint,
        metrics_endpoint=req.metrics_endpoint,
        is_lab_service=False,
        simulation_allowed=False,
        recovery_allowed=False,
        status="unknown",
        latency_threshold_ms=req.latency_threshold_ms,
        error_rate_threshold_pct=req.error_rate_threshold_pct,
        cpu_threshold_pct=req.cpu_threshold_pct,
    )
    db.add(svc)
    db.flush()
    db.add(
        AuditLog(
            organization_id=user.organization_id,
            user_id=user.id,
            action="service.register",
            resource_type="service",
            resource_id=str(svc.id),
            outcome="success",
            ip_address=client_ip(request),
            details_json={"slug": svc.slug, "base_url": safe_url},
        )
    )
    db.commit()
    db.refresh(svc)
    return ServiceOut.model_validate(svc)


@router.patch("/services/{service_id}/thresholds", response_model=ServiceOut)
def update_thresholds(
    service_id: int,
    req: ServiceThresholdUpdateRequest,
    user: User = Depends(require_roles("admin", "operator")),
    db: Session = Depends(get_db),
) -> ServiceOut:
    svc = get_authorized_service(service_id, user, db)
    svc.latency_threshold_ms = req.latency_threshold_ms
    svc.error_rate_threshold_pct = req.error_rate_threshold_pct
    svc.cpu_threshold_pct = req.cpu_threshold_pct
    db.commit()
    db.refresh(svc)
    return ServiceOut.model_validate(svc)


@router.post("/projects/{project_id}/dependencies", status_code=status.HTTP_201_CREATED)
def add_dependency(
    project_id: int,
    req: DependencyCreateRequest,
    user: User = Depends(require_roles("admin", "operator")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    project = get_authorized_project(project_id, user, db)
    if req.source_service_id == req.target_service_id:
        raise HTTPException(status_code=400, detail="Self-dependencies are not allowed")
    src = db.get(Service, req.source_service_id)
    dst = db.get(Service, req.target_service_id)
    if not src or not dst or src.project_id != project.id or dst.project_id != project.id:
        raise HTTPException(status_code=404, detail="Source or target service not found in project")

    existing = db.scalar(
        select(ServiceDependency).where(
            ServiceDependency.project_id == project.id,
            ServiceDependency.source_service_id == src.id,
            ServiceDependency.target_service_id == dst.id,
        )
    )
    if existing:
        raise HTTPException(status_code=409, detail="Dependency already exists")

    dep = ServiceDependency(
        project_id=project.id,
        source_service_id=src.id,
        target_service_id=dst.id,
        dependency_type=req.dependency_type,
        source_of_truth="config",
        criticality=req.criticality,
    )
    db.add(dep)
    db.commit()
    db.refresh(dep)
    return {"id": dep.id, "source": src.slug, "target": dst.slug, "criticality": dep.criticality}
