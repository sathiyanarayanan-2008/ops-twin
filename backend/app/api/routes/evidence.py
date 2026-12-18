"""Operational Evidence Center & Export routes (Module 8)."""

import asyncio
import json
import time
from datetime import UTC, datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_authorized_project, require_roles
from app.db.models import Incident, Project, Service, User
from app.db.session import get_db
from app.services.agents import run_multi_agent_investigation
from app.services.anomaly import detect_anomalies_for_service
from app.services.evidence import build_evidence_repository, export_evidence_csv, record_benchmark_result
from app.services.monitor import poll_single_service
from app.services.recovery import (
    create_recovery_proposal,
    decide_recovery_proposal,
    execute_approved_recovery,
)
from app.services.simulator import start_simulation, stop_simulation

router = APIRouter(prefix="/api/v1/evidence", tags=["Operational Evidence Center"])


@router.get("/projects/{project_id}")
def get_evidence_repository(
    project: Project = Depends(get_authorized_project),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return build_evidence_repository(db, project.id)


@router.post("/projects/{project_id}/benchmark")
async def run_controlled_benchmark(
    project_id: int,
    fault_type: Literal["latency_delay", "http_503"] = Query(default="latency_delay"),
    service_slug: str | None = Query(default=None),
    user: User = Depends(require_roles("admin", "operator")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """
    Execute a live 7-step controlled reliability benchmark against an isolated lab service:
    1. Poll baseline samples
    2. Inject bounded fault (latency_delay or http_503)
    3. Poll degraded samples & detect anomaly (auto-opening incident when severe)
    4. Run 6-agent investigation
    5. Propose, approve & execute safe fault-clear recovery
    6. Poll post-recovery samples
    7. Persist & return real measured comparison + stage timings
    """
    project = get_authorized_project(project_id, user, db)
    stmt = select(Service).where(
        Service.project_id == project.id,
        Service.is_lab_service.is_(True),
        Service.simulation_allowed.is_(True),
    )
    if service_slug:
        stmt = stmt.where(Service.slug == service_slug)
    target = db.scalar(stmt)
    if target is None:
        raise HTTPException(status_code=400, detail="No allowlisted lab service registered in project.")

    # Step 1: Baseline (5 live polls)
    baseline_samples = []
    for _ in range(5):
        baseline_samples.append(await poll_single_service(db, target, source="benchmark_baseline"))
        await asyncio.sleep(0.05)

    if not any(s.is_up for s in baseline_samples):
        raise HTTPException(
            status_code=503,
            detail=f"Lab service '{target.slug}' is unreachable. Start lab services before running benchmark.",
        )

    # Step 2 & 3: Inject bounded fault
    sim = await start_simulation(
        db=db,
        svc=target,
        user=user,
        fault_type=fault_type,
        intensity=1.5,
        duration_seconds=20,
        notes=f"Automated controlled reliability benchmark ({fault_type})",
    )
    degraded_samples = []
    for _ in range(4):
        degraded_samples.append(await poll_single_service(db, target, source="benchmark_degraded"))
        await asyncio.sleep(0.05)

    t_anom = time.perf_counter()
    anomaly_res = detect_anomalies_for_service(db, target, min_samples=5)
    anomaly_detection_ms = round((time.perf_counter() - t_anom) * 1000.0, 2)

    # Step 4: Use auto-created incident if triggered, else create benchmark incident, then investigate
    inc = db.get(Incident, anomaly_res["auto_incident_id"]) if anomaly_res.get("auto_incident_id") else None
    if inc is None:
        inc = Incident(
            project_id=project.id,
            service_id=target.id,
            title=f"[Benchmark] Controlled {fault_type} Fault on {target.slug}",
            severity="high",
            status="open",
            summary=f"Controlled benchmark fault injection ({fault_type}).",
            is_simulation_related=True,
        )
        db.add(inc)
        db.commit()
        db.refresh(inc)

    t_inv = time.perf_counter()
    await run_multi_agent_investigation(db, inc)
    investigation_ms = round((time.perf_counter() - t_inv) * 1000.0, 2)

    # Step 5: Propose, approve & execute safe recovery
    t_rec = time.perf_counter()
    approval = create_recovery_proposal(
        db=db,
        svc=target,
        user=user,
        action_type="disable_simulated_fault",
        reason=f"Controlled benchmark recovery verification ({fault_type})",
        rollback_plan="Re-enable simulation if needed",
        incident_id=inc.id,
    )
    decide_recovery_proposal(db, approval, user, "approved", "Benchmark operator approval")
    action = await execute_approved_recovery(db, approval, user)
    recovery_ms = round((time.perf_counter() - t_rec) * 1000.0, 2)

    # Ensure simulation marked stopped
    db.refresh(sim)
    if sim.status == "active":
        await stop_simulation(db, sim, user=user, reason="benchmark_complete")

    # Step 6: Post-recovery polls
    recovered_samples = []
    for _ in range(5):
        recovered_samples.append(await poll_single_service(db, target, source="benchmark_recovered"))
        await asyncio.sleep(0.05)

    def _summarize(rows):
        lats = [r.latency_ms for r in rows if r.latency_ms is not None]
        errs = [r.error_rate_pct for r in rows if r.error_rate_pct is not None]
        cpus = [r.cpu_pct for r in rows if r.cpu_pct is not None]
        mems = [r.memory_mb for r in rows if r.memory_mb is not None]
        rps = [r.throughput_rps for r in rows if r.throughput_rps is not None]
        up_pct = round((sum(1 for r in rows if r.is_up) / len(rows)) * 100.0, 2) if rows else 0.0
        return {
            "sample_count": len(rows),
            "avg_latency_ms": round(sum(lats) / len(lats), 2) if lats else None,
            "max_latency_ms": round(max(lats), 2) if lats else None,
            "availability_pct": up_pct,
            "avg_error_rate_pct": round(sum(errs) / len(errs), 2) if errs else None,
            "avg_cpu_pct": round(sum(cpus) / len(cpus), 2) if cpus else None,
            "avg_memory_mb": round(sum(mems) / len(mems), 2) if mems else None,
            "avg_throughput_rps": round(sum(rps) / len(rps), 3) if rps else None,
            "timestamp": datetime.now(UTC).isoformat(),
        }

    bench = record_benchmark_result(
        db=db,
        project_id=project.id,
        user=user,
        title=f"Controlled {fault_type} Benchmark ({target.slug})",
        methodology=(
            f"5 baseline polls -> bounded {fault_type} fault (intensity 1.5) -> 4 degraded polls -> "
            "anomaly sweep & 6-agent investigation -> human-approved fault clear -> 5 post-recovery polls."
        ),
        sample_size=len(baseline_samples) + len(degraded_samples) + len(recovered_samples),
        baseline_metrics=_summarize(baseline_samples),
        degraded_metrics=_summarize(degraded_samples),
        recovered_metrics=_summarize(recovered_samples),
    )

    return {
        "benchmark_id": bench.id,
        "fault_type": fault_type,
        "service_slug": target.slug,
        "incident_id": inc.id,
        "auto_incident_created": anomaly_res.get("auto_incident_id") is not None,
        "recovery_action_id": action.id,
        "verification_passed": action.verification_passed,
        "anomalies_detected": len(anomaly_res["anomalies"]),
        "stage_timings_ms": {
            "anomaly_detection_ms": anomaly_detection_ms,
            "investigation_ms": investigation_ms,
            "recovery_ms": recovery_ms,
        },
        "comparison": bench.comparison_json,
        "baseline_metrics": bench.baseline_metrics_json,
        "degraded_metrics": bench.degraded_metrics_json,
        "recovered_metrics": bench.recovered_metrics_json,
    }


@router.get("/projects/{project_id}/export/json")
def export_json(
    project: Project = Depends(get_authorized_project),
    db: Session = Depends(get_db),
) -> Response:
    payload = build_evidence_repository(db, project.id)
    return Response(
        content=json.dumps(payload, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="opstwin-evidence-project-{project.id}.json"'},
    )


@router.get("/projects/{project_id}/export/csv")
def export_csv(
    project: Project = Depends(get_authorized_project),
    db: Session = Depends(get_db),
) -> Response:
    csv_text = export_evidence_csv(db, project.id)
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="opstwin-evidence-project-{project.id}.csv"'},
    )
