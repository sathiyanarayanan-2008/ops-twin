"""Operational Evidence Center & Repeatable Controlled Benchmark Runner (Module 8)."""

import csv
import io
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.db.models import (
    AgentRun,
    Alert,
    BenchmarkRun,
    DeploymentRecord,
    Incident,
    InvestigationEvidence,
    MetricSample,
    RecoveryAction,
    RecoveryApproval,
    Service,
    SimulationRun,
    User,
)


def build_evidence_repository(db: Session, project_id: int) -> dict[str, Any]:
    incidents = list(
        db.scalars(select(Incident).where(Incident.project_id == project_id).order_by(desc(Incident.opened_at)).limit(50))
    )
    alerts = list(
        db.scalars(select(Alert).where(Alert.project_id == project_id).order_by(desc(Alert.created_at)).limit(50))
    )
    agent_runs = list(
        db.scalars(select(AgentRun).where(AgentRun.project_id == project_id).order_by(desc(AgentRun.created_at)).limit(100))
    )
    evidence_bundles = list(
        db.scalars(
            select(InvestigationEvidence)
            .where(InvestigationEvidence.project_id == project_id)
            .order_by(desc(InvestigationEvidence.created_at))
            .limit(50)
        )
    )
    simulations = list(
        db.scalars(
            select(SimulationRun)
            .where(SimulationRun.project_id == project_id)
            .order_by(desc(SimulationRun.started_at))
            .limit(50)
        )
    )
    approvals = list(
        db.scalars(
            select(RecoveryApproval)
            .where(RecoveryApproval.project_id == project_id)
            .order_by(desc(RecoveryApproval.created_at))
            .limit(50)
        )
    )
    actions = list(
        db.scalars(
            select(RecoveryAction)
            .where(RecoveryAction.project_id == project_id)
            .order_by(desc(RecoveryAction.executed_at))
            .limit(50)
        )
    )
    benchmarks = list(
        db.scalars(
            select(BenchmarkRun)
            .where(BenchmarkRun.project_id == project_id)
            .order_by(desc(BenchmarkRun.created_at))
            .limit(20)
        )
    )
    deployments = list(
        db.scalars(
            select(DeploymentRecord)
            .where(DeploymentRecord.project_id == project_id)
            .order_by(desc(DeploymentRecord.deployed_at))
            .limit(30)
        )
    )
    recent_samples = list(
        db.scalars(
            select(MetricSample)
            .where(MetricSample.project_id == project_id)
            .order_by(desc(MetricSample.recorded_at))
            .limit(100)
        )
    )
    services = {s.id: s.slug for s in db.scalars(select(Service).where(Service.project_id == project_id))}

    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "project_id": project_id,
        "counts": {
            "incidents": len(incidents),
            "alerts": len(alerts),
            "agent_runs": len(agent_runs),
            "simulations": len(simulations),
            "recovery_actions": len(actions),
            "benchmarks": len(benchmarks),
            "deployments": len(deployments),
            "metric_samples": len(recent_samples),
        },
        "incidents": [
            {
                "id": i.id,
                "service": services.get(i.service_id, str(i.service_id)),
                "title": i.title,
                "severity": i.severity,
                "status": i.status,
                "investigation_mode": i.investigation_mode,
                "probable_root_cause": i.probable_root_cause,
                "recommended_action": i.recommended_action,
                "is_simulation_related": i.is_simulation_related,
                "opened_at": i.opened_at.isoformat(),
                "resolved_at": i.resolved_at.isoformat() if i.resolved_at else None,
            }
            for i in incidents
        ],
        "agent_runs": [
            {
                "id": r.id,
                "incident_id": r.incident_id,
                "agent_name": r.agent_name,
                "execution_mode": r.execution_mode,
                "model_used": r.model_used,
                "duration_ms": r.duration_ms,
                "confidence": r.confidence,
                "output_json": r.output_json,
                "created_at": r.created_at.isoformat(),
            }
            for r in agent_runs
        ],
        "simulations": [
            {
                "id": s.id,
                "service": services.get(s.service_id, str(s.service_id)),
                "fault_type": s.fault_type,
                "intensity": s.intensity,
                "duration_seconds": s.duration_seconds,
                "status": s.status,
                "started_at": s.started_at.isoformat(),
                "ended_at": s.ended_at.isoformat() if s.ended_at else None,
                "baseline_snapshot": s.baseline_snapshot_json,
                "during_snapshot": s.during_snapshot_json,
                "post_recovery_snapshot": s.post_recovery_snapshot_json,
            }
            for s in simulations
        ],
        "recovery_actions": [
            {
                "id": a.id,
                "service": services.get(a.service_id, str(a.service_id)),
                "approval_id": a.approval_id,
                "action_type": a.action_type,
                "status": a.status,
                "verification_passed": a.verification_passed,
                "pre_check": a.pre_check_json,
                "post_check": a.post_check_json,
                "details": a.details,
                "executed_at": a.executed_at.isoformat(),
            }
            for a in actions
        ],
        "recovery_approvals": [
            {
                "id": ap.id,
                "service_slug": ap.target_service_slug,
                "action_type": ap.action_type,
                "status": ap.status,
                "reason": ap.reason,
                "decided_at": ap.decided_at.isoformat() if ap.decided_at else None,
            }
            for ap in approvals
        ],
        "benchmarks": [
            {
                "id": b.id,
                "title": b.title,
                "methodology": b.methodology,
                "sample_size": b.sample_size,
                "status": b.status,
                "baseline_metrics": b.baseline_metrics_json,
                "degraded_metrics": b.degraded_metrics_json,
                "recovered_metrics": b.recovered_metrics_json,
                "comparison": b.comparison_json,
                "started_at": b.started_at.isoformat(),
                "completed_at": b.completed_at.isoformat() if b.completed_at else None,
            }
            for b in benchmarks
        ],
        "deployments": [
            {
                "id": d.id,
                "version": d.version,
                "environment": d.environment,
                "platform": d.platform,
                "commit_sha": d.commit_sha,
                "status": d.status,
                "notes": d.notes,
                "deployed_at": d.deployed_at.isoformat(),
            }
            for d in deployments
        ],
        "evidence_bundles": [
            {
                "id": eb.id,
                "incident_id": eb.incident_id,
                "evidence_type": eb.evidence_type,
                "title": eb.title,
                "created_at": eb.created_at.isoformat(),
            }
            for eb in evidence_bundles
        ],
    }


def _csv_safe(value: Any) -> str:
    """Neutralize CSV formula injection (CWE-1236) on string fields."""
    if value is None:
        return ""
    text = str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{text}"
    return text


def export_evidence_csv(db: Session, project_id: int) -> str:
    """Export recent telemetry samples, incidents, and recovery actions as flat CSV."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "record_type",
            "id",
            "timestamp",
            "service_slug",
            "metric_or_action",
            "value_or_status",
            "latency_ms",
            "error_rate_pct",
            "notes",
        ]
    )
    services = {s.id: s.slug for s in db.scalars(select(Service).where(Service.project_id == project_id))}

    samples = list(
        db.scalars(
            select(MetricSample)
            .where(MetricSample.project_id == project_id)
            .order_by(desc(MetricSample.recorded_at))
            .limit(200)
        )
    )
    for s in samples:
        writer.writerow(
            [
                "metric_sample",
                s.id,
                s.recorded_at.isoformat(),
                services.get(s.service_id, str(s.service_id)),
                s.source,
                "UP" if s.is_up else "DOWN",
                s.latency_ms if s.latency_ms is not None else "",
                s.error_rate_pct if s.error_rate_pct is not None else "",
                _csv_safe(s.raw_error or ""),
            ]
        )

    actions = list(
        db.scalars(
            select(RecoveryAction)
            .where(RecoveryAction.project_id == project_id)
            .order_by(desc(RecoveryAction.executed_at))
            .limit(50)
        )
    )
    for a in actions:
        writer.writerow(
            [
                "recovery_action",
                a.id,
                a.executed_at.isoformat(),
                services.get(a.service_id, str(a.service_id)),
                a.action_type,
                "VERIFIED" if a.verification_passed else "UNVERIFIED",
                a.post_check_json.get("latency_ms", ""),
                a.post_check_json.get("error_rate_pct", ""),
                _csv_safe(a.details),
            ]
        )

    return output.getvalue()


def record_benchmark_result(
    db: Session,
    project_id: int,
    user: User | None,
    title: str,
    methodology: str,
    sample_size: int,
    baseline_metrics: dict[str, Any],
    degraded_metrics: dict[str, Any],
    recovered_metrics: dict[str, Any],
) -> BenchmarkRun:
    base_lat = baseline_metrics.get("avg_latency_ms")
    deg_lat = degraded_metrics.get("avg_latency_ms")
    rec_lat = recovered_metrics.get("avg_latency_ms")

    latency_recovery_pct = None
    if isinstance(deg_lat, int | float) and isinstance(rec_lat, int | float) and deg_lat > 0:
        latency_recovery_pct = round(((deg_lat - rec_lat) / deg_lat) * 100.0, 2)

    comparison = {
        "baseline_avg_latency_ms": base_lat,
        "degraded_avg_latency_ms": deg_lat,
        "recovered_avg_latency_ms": rec_lat,
        "latency_reduction_from_degraded_pct": latency_recovery_pct,
        "baseline_availability_pct": baseline_metrics.get("availability_pct"),
        "degraded_availability_pct": degraded_metrics.get("availability_pct"),
        "recovered_availability_pct": recovered_metrics.get("availability_pct"),
        "sample_size": sample_size,
    }
    now = datetime.now(UTC)
    bench = BenchmarkRun(
        project_id=project_id,
        executed_by=user.id if user else None,
        title=title,
        methodology=methodology,
        sample_size=sample_size,
        status="completed",
        baseline_metrics_json=baseline_metrics,
        degraded_metrics_json=degraded_metrics,
        recovered_metrics_json=recovered_metrics,
        comparison_json=comparison,
        started_at=now,
        completed_at=now,
    )
    db.add(bench)
    db.commit()
    db.refresh(bench)
    return bench
