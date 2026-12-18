"""Infrastructure Digital Twin dependency graph & failure propagation engine (Module 2)."""

from collections import deque
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Alert, MetricSample, Service, ServiceDependency


def build_digital_twin_graph(db: Session, project_id: int) -> dict[str, Any]:
    """
    Build the service dependency graph strictly from configured Service & ServiceDependency records
    enriched with latest real telemetry samples and open alerts.
    """
    services = list(db.scalars(select(Service).where(Service.project_id == project_id).order_by(Service.id)))
    deps = list(
        db.scalars(select(ServiceDependency).where(ServiceDependency.project_id == project_id))
    )

    # Bulk fetch latest MetricSample per service and open alert counts (eliminates N+1 queries)
    service_ids = [s.id for s in services]
    latest_by_service: dict[int, MetricSample] = {}
    alerts_by_service: dict[int, int] = {}

    if service_ids:
        max_id_subq = (
            select(func.max(MetricSample.id).label("max_id"))
            .where(MetricSample.service_id.in_(service_ids))
            .group_by(MetricSample.service_id)
            .subquery()
        )
        for sample in db.scalars(select(MetricSample).where(MetricSample.id.in_(select(max_id_subq.c.max_id)))):
            latest_by_service[sample.service_id] = sample

        alert_rows = db.execute(
            select(Alert.service_id, func.count(Alert.id))
            .where(Alert.service_id.in_(service_ids), Alert.status == "open")
            .group_by(Alert.service_id)
        ).all()
        alerts_by_service = {int(row[0]): int(row[1]) for row in alert_rows}

    nodes: list[dict[str, Any]] = []
    for svc in services:
        latest = latest_by_service.get(svc.id)
        open_alerts_count = alerts_by_service.get(svc.id, 0)
        nodes.append(
            {
                "id": str(svc.id),
                "service_id": svc.id,
                "slug": svc.slug,
                "name": svc.name,
                "service_type": svc.service_type,
                "status": svc.status,
                "is_lab_service": svc.is_lab_service,
                "simulation_allowed": svc.simulation_allowed,
                "recovery_allowed": svc.recovery_allowed,
                "open_alerts": open_alerts_count,
                "last_checked_at": svc.last_checked_at.isoformat() if svc.last_checked_at else None,
                "latest_metrics": {
                    "is_up": latest.is_up if latest else None,
                    "latency_ms": latest.latency_ms if latest else None,
                    "error_rate_pct": latest.error_rate_pct if latest else None,
                    "throughput_rps": latest.throughput_rps if latest else None,
                    "cpu_pct": latest.cpu_pct if latest else None,
                    "memory_mb": latest.memory_mb if latest else None,
                    "uptime_seconds": latest.uptime_seconds if latest else None,
                },
            }
        )

    edges: list[dict[str, Any]] = [
        {
            "id": f"dep-{d.id}",
            "source": str(d.source_service_id),
            "target": str(d.target_service_id),
            "source_service_id": d.source_service_id,
            "target_service_id": d.target_service_id,
            "dependency_type": d.dependency_type,
            "source_of_truth": d.source_of_truth,
            "criticality": d.criticality,
        }
        for d in deps
    ]

    # Compute real-time upstream impact if any node is degraded or down
    impacted_map = compute_failure_propagation(services, deps)

    return {
        "project_id": project_id,
        "nodes": nodes,
        "edges": edges,
        "propagation_summary": impacted_map,
    }


def compute_failure_propagation(
    services: list[Service],
    deps: list[ServiceDependency],
    origin_service_id: int | None = None,
) -> dict[str, Any]:
    """
    Traverse reverse dependency edges (target -> upstream callers) to compute blast radius.
    If origin_service_id is provided, simulates propagation from that origin node;
    otherwise computes live propagation from currently down/degraded services.
    """
    svc_by_id = {s.id: s for s in services}
    # reverse graph: if A depends on B (source=A, target=B), failure in B impacts A
    reverse_adj: dict[int, list[tuple[int, str]]] = {s.id: [] for s in services}
    for d in deps:
        reverse_adj.setdefault(d.target_service_id, []).append((d.source_service_id, d.criticality))

    if origin_service_id is not None:
        origins = [origin_service_id] if origin_service_id in svc_by_id else []
    else:
        origins = [s.id for s in services if s.status in {"down", "degraded"}]

    impacted: dict[int, dict[str, Any]] = {}
    queue: deque[tuple[int, int, str]] = deque((oid, 0, "origin") for oid in origins)

    while queue:
        curr_id, hop, reason = queue.popleft()
        if curr_id in impacted and impacted[curr_id]["hop_distance"] <= hop:
            continue
        svc = svc_by_id.get(curr_id)
        if not svc:
            continue
        impacted[curr_id] = {
            "service_id": svc.id,
            "slug": svc.slug,
            "name": svc.name,
            "hop_distance": hop,
            "impact_level": "primary_fault" if hop == 0 else ("direct_upstream" if hop == 1 else "indirect_upstream"),
            "reason": reason,
        }
        for caller_id, criticality in reverse_adj.get(curr_id, []):
            queue.append((caller_id, hop + 1, f"Depends on {svc.slug} (criticality={criticality})"))

    return {
        "origin_service_ids": origins,
        "impacted_services": sorted(impacted.values(), key=lambda x: x["hop_distance"]),
    }
