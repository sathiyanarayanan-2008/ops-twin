"""Idempotent seed data for OpsTwin AI demo organization and isolated lab topology."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.models import (
    AuditLog,
    DeploymentRecord,
    Organization,
    Project,
    Service,
    ServiceDependency,
    User,
)


def seed_initial_data(db: Session) -> None:
    settings = get_settings()

    org = db.scalar(select(Organization).where(Organization.slug == "team-hackers"))
    if org is None:
        org = Organization(name="Team Hackers (Infriqa 2026)", slug="team-hackers")
        db.add(org)
        db.flush()

    demo_users = [
        ("admin@opstwin.dev", "Alex Rivera (SRE Admin)", "OpsTwinAdmin!2026", "admin"),
        ("operator@opstwin.dev", "Priya Nair (Reliability Operator)", "OpsTwinOps!2026", "operator"),
        ("viewer@opstwin.dev", "Sam Chen (Observer)", "OpsTwinView!2026", "viewer"),
    ]
    if settings.demo_seed_enabled:
        for email, full_name, raw_pw, role in demo_users:
            if db.scalar(select(User).where(User.email == email)) is None:
                db.add(
                    User(
                        organization_id=org.id,
                        email=email,
                        full_name=full_name,
                        password_hash=hash_password(raw_pw),
                        role=role,
                        is_active=True,
                    )
                )

    project = db.scalar(
        select(Project).where(Project.organization_id == org.id, Project.slug == "opstwin-lab")
    )
    if project is None:
        project = Project(
            organization_id=org.id,
            name="OpsTwin Controlled Lab",
            slug="opstwin-lab",
            environment="lab",
            description=(
                "Isolated demonstration microservices for controlled reliability telemetry, "
                "digital twin modeling, anomaly detection, and human-approved recovery."
            ),
            cpu_hourly_rate_usd=0.045,
            mem_gb_hourly_rate_usd=0.008,
        )
        db.add(project)
        db.flush()

    # Register the 3 isolated lab microservices + control plane API self-node
    seed_services = [
        {
            "name": "Lab API Gateway",
            "slug": "lab-api-gateway",
            "service_type": "api",
            "base_url": settings.lab_gateway_url,
            "health_endpoint": "/health",
            "metrics_endpoint": "/metrics",
            "is_lab_service": True,
            "simulation_allowed": True,
            "recovery_allowed": True,
            "latency_threshold_ms": 250.0,
            "error_rate_threshold_pct": 5.0,
            "cpu_threshold_pct": 85.0,
            "metadata_json": {"tier": "edge", "owner": "Team Hackers", "sample_label": "CONTROLLED_LAB_SERVICE"},
        },
        {
            "name": "Lab Backend Worker",
            "slug": "lab-backend-worker",
            "service_type": "worker",
            "base_url": settings.lab_worker_url,
            "health_endpoint": "/health",
            "metrics_endpoint": "/metrics",
            "is_lab_service": True,
            "simulation_allowed": True,
            "recovery_allowed": True,
            "latency_threshold_ms": 300.0,
            "error_rate_threshold_pct": 5.0,
            "cpu_threshold_pct": 85.0,
            "metadata_json": {"tier": "compute", "owner": "Team Hackers", "sample_label": "CONTROLLED_LAB_SERVICE"},
        },
        {
            "name": "Lab DB Service",
            "slug": "lab-db-service",
            "service_type": "database",
            "base_url": settings.lab_db_service_url,
            "health_endpoint": "/health",
            "metrics_endpoint": "/metrics",
            "is_lab_service": True,
            "simulation_allowed": True,
            "recovery_allowed": True,
            "latency_threshold_ms": 200.0,
            "error_rate_threshold_pct": 3.0,
            "cpu_threshold_pct": 85.0,
            "metadata_json": {"tier": "data", "owner": "Team Hackers", "sample_label": "CONTROLLED_LAB_SERVICE"},
        },
        {
            "name": "OpsTwin Control API",
            "slug": "opstwin-control-api",
            "service_type": "frontend",
            "base_url": f"http://127.0.0.1:{settings.api_port}",
            "health_endpoint": "/health",
            "metrics_endpoint": "/health/telemetry-summary",
            "is_lab_service": False,
            "simulation_allowed": False,
            "recovery_allowed": False,
            "latency_threshold_ms": 250.0,
            "error_rate_threshold_pct": 2.0,
            "cpu_threshold_pct": 85.0,
            "metadata_json": {"tier": "control-plane", "owner": "Team Hackers"},
        },
    ]

    slug_to_service: dict[str, Service] = {}
    for svc_data in seed_services:
        svc = db.scalar(
            select(Service).where(Service.project_id == project.id, Service.slug == svc_data["slug"])
        )
        if svc is None:
            svc = Service(project_id=project.id, **svc_data)
            db.add(svc)
            db.flush()
        slug_to_service[svc.slug] = svc

    # Explicit configuration-derived dependency edges (no fabricated auto-discovery)
    edges = [
        ("opstwin-control-api", "lab-api-gateway", "http", "config", "medium"),
        ("lab-api-gateway", "lab-backend-worker", "http", "config", "high"),
        ("lab-api-gateway", "lab-db-service", "http", "config", "high"),
        ("lab-backend-worker", "lab-db-service", "sql_http", "config", "critical"),
    ]
    for src_slug, dst_slug, dep_type, sot, crit in edges:
        src = slug_to_service[src_slug]
        dst = slug_to_service[dst_slug]
        existing_edge = db.scalar(
            select(ServiceDependency).where(
                ServiceDependency.project_id == project.id,
                ServiceDependency.source_service_id == src.id,
                ServiceDependency.target_service_id == dst.id,
            )
        )
        if existing_edge is None:
            db.add(
                ServiceDependency(
                    project_id=project.id,
                    source_service_id=src.id,
                    target_service_id=dst.id,
                    dependency_type=dep_type,
                    source_of_truth=sot,
                    criticality=crit,
                )
            )

    if db.scalar(select(DeploymentRecord).where(DeploymentRecord.project_id == project.id)) is None:
        db.add(
            DeploymentRecord(
                project_id=project.id,
                version="1.0.0-local",
                environment="local-dev",
                platform="Local FastAPI + Next.js",
                commit_sha="local-workspace",
                status="active",
                notes="Initial local OpsTwin AI environment seeded. Infriqa cloud deployment pending platform credentials.",
            )
        )

    if db.scalar(select(AuditLog).where(AuditLog.organization_id == org.id)) is None:
        db.add(
            AuditLog(
                organization_id=org.id,
                user_id=None,
                action="system.seed",
                resource_type="project",
                resource_id=str(project.id),
                outcome="success",
                ip_address="127.0.0.1",
                details_json={"note": "Seeded controlled lab services and demo RBAC roles."},
            )
        )

    db.commit()
