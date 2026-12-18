"""Recovery Orchestrator (Module 6) - Human-approved, cooldown-enforced, audited remediation."""

from datetime import UTC, datetime, timedelta

import httpx
from fastapi import HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import validate_service_url
from app.core.telemetry import RECOVERY_ACTIONS_TOTAL
from app.db.models import (
    Alert,
    AuditLog,
    Incident,
    RecoveryAction,
    RecoveryApproval,
    Service,
    SimulationRun,
    User,
)
from app.services.monitor import poll_single_service
from app.services.ws_manager import ws_manager

ALLOWLISTED_ACTIONS = {
    "disable_simulated_fault",
    "reset_lab_service",
    "rerun_health_check",
    "recommend_rollback",
}


def create_recovery_proposal(
    db: Session,
    svc: Service,
    user: User,
    action_type: str,
    reason: str,
    rollback_plan: str,
    incident_id: int | None = None,
) -> RecoveryApproval:
    if action_type not in ALLOWLISTED_ACTIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Action '{action_type}' is not in the allowlisted remediation catalog.",
        )
    if action_type in {"disable_simulated_fault", "reset_lab_service"} and (
        not svc.is_lab_service or not svc.recovery_allowed
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"State-changing remediation is disabled for non-lab service '{svc.slug}'.",
        )

    if incident_id is not None:
        inc = db.get(Incident, incident_id)
        if inc is None or inc.project_id != svc.project_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Linked incident not found in this project.",
            )

    approval = RecoveryApproval(
        project_id=svc.project_id,
        incident_id=incident_id,
        service_id=svc.id,
        requested_by=user.id,
        action_type=action_type,
        target_service_slug=svc.slug,
        reason=reason,
        rollback_plan=rollback_plan,
        status="pending",
    )
    db.add(approval)
    db.add(
        AuditLog(
            organization_id=user.organization_id,
            user_id=user.id,
            action="recovery.propose",
            resource_type="recovery_approval",
            resource_id=svc.slug,
            outcome="success",
            details_json={"action_type": action_type, "reason": reason},
        )
    )
    db.commit()
    db.refresh(approval)
    return approval


def decide_recovery_proposal(
    db: Session,
    approval: RecoveryApproval,
    user: User,
    decision: str,
    comment: str = "",
) -> RecoveryApproval:
    if approval.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Approval #{approval.id} is already '{approval.status}'.",
        )
    approval.status = decision
    approval.approved_by = user.id
    approval.decision_comment = comment
    approval.decided_at = datetime.now(UTC)
    db.add(
        AuditLog(
            organization_id=user.organization_id,
            user_id=user.id,
            action=f"recovery.{decision}",
            resource_type="recovery_approval",
            resource_id=str(approval.id),
            outcome="success",
            details_json={"comment": comment, "action_type": approval.action_type},
        )
    )
    db.commit()
    db.refresh(approval)
    return approval


async def execute_approved_recovery(db: Session, approval: RecoveryApproval, user: User) -> RecoveryAction:
    settings = get_settings()
    if approval.status != "approved":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Human approval is required before executing any recovery action.",
        )

    svc = db.get(Service, approval.service_id)
    if svc is None:
        raise HTTPException(status_code=404, detail="Target service not found")

    # Enforce cooldown between state-changing executions on the same service
    cooldown_cutoff = datetime.now(UTC) - timedelta(seconds=settings.recovery_cooldown_seconds)
    recent_exec = db.scalar(
        select(RecoveryAction)
        .where(
            RecoveryAction.service_id == svc.id,
            RecoveryAction.action_type == approval.action_type,
            RecoveryAction.executed_at >= cooldown_cutoff,
        )
        .order_by(desc(RecoveryAction.executed_at))
        .limit(1)
    )
    if recent_exec is not None and approval.action_type != "rerun_health_check":
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                f"Recovery cooldown active ({settings.recovery_cooldown_seconds}s) for "
                f"'{svc.slug}' ({approval.action_type})."
            ),
        )

    # Pre-check measurement
    pre_sample = await poll_single_service(db, svc, source="recovery_pre_check")
    pre_check = {
        "is_up": pre_sample.is_up,
        "latency_ms": pre_sample.latency_ms,
        "error_rate_pct": pre_sample.error_rate_pct,
        "timestamp": pre_sample.recorded_at.isoformat(),
    }

    safe_base = validate_service_url(svc.base_url, allow_lab_hosts=True)
    details = ""
    exec_status = "completed"

    if approval.action_type == "disable_simulated_fault":
        if not svc.is_lab_service or not svc.recovery_allowed:
            raise HTTPException(status_code=403, detail="Service does not permit fault remediation.")
        async with httpx.AsyncClient(timeout=4.0, trust_env=False) as client:
            resp = await client.post(f"{safe_base}/_fault/clear")
            resp.raise_for_status()
        # Mark active simulations on this service as stopped
        active_sims = list(
            db.scalars(
                select(SimulationRun).where(
                    SimulationRun.service_id == svc.id,
                    SimulationRun.status == "active",
                )
            )
        )
        now = datetime.now(UTC)
        for sim in active_sims:
            sim.status = "stopped"
            sim.ended_at = now
        details = f"Cleared simulated fault on allowlisted lab service {svc.slug}."

    elif approval.action_type == "reset_lab_service":
        if not svc.is_lab_service or not svc.recovery_allowed:
            raise HTTPException(status_code=403, detail="Service does not permit configuration reset.")
        async with httpx.AsyncClient(timeout=4.0, trust_env=False) as client:
            resp = await client.post(f"{safe_base}/_fault/reset")
            resp.raise_for_status()
        active_sims = list(
            db.scalars(
                select(SimulationRun).where(
                    SimulationRun.service_id == svc.id,
                    SimulationRun.status == "active",
                )
            )
        )
        now = datetime.now(UTC)
        for sim in active_sims:
            sim.status = "stopped"
            sim.ended_at = now
        details = f"Reset fault & error counters on allowlisted lab service {svc.slug}."

    elif approval.action_type == "rerun_health_check":
        details = f"Executed verification health probe on {svc.slug}."

    elif approval.action_type == "recommend_rollback":
        details = (
            f"Recorded human-approved rollback procedure for {svc.slug}. "
            f"Rollback plan: {approval.rollback_plan}"
        )

    # Post-check verification measurement
    post_sample = await poll_single_service(db, svc, source="recovery_post_check")
    if active_sims := list(
        db.scalars(
            select(SimulationRun)
            .where(SimulationRun.service_id == svc.id, SimulationRun.status == "stopped")
            .order_by(desc(SimulationRun.ended_at))
            .limit(1)
        )
    ):
        latest_sim = active_sims[0]
        if not latest_sim.post_recovery_snapshot_json:
            latest_sim.post_recovery_snapshot_json = {
                "timestamp": post_sample.recorded_at.isoformat(),
                "is_up": post_sample.is_up,
                "http_status": post_sample.http_status,
                "latency_ms": post_sample.latency_ms,
                "error_rate_pct": post_sample.error_rate_pct,
                "cpu_pct": post_sample.cpu_pct,
                "memory_mb": post_sample.memory_mb,
            }

    post_check = {
        "is_up": post_sample.is_up,
        "latency_ms": post_sample.latency_ms,
        "error_rate_pct": post_sample.error_rate_pct,
        "timestamp": post_sample.recorded_at.isoformat(),
    }

    verification_passed = bool(
        post_sample.is_up
        and (post_sample.latency_ms is None or post_sample.latency_ms <= svc.latency_threshold_ms)
        and (post_sample.error_rate_pct is None or post_sample.error_rate_pct <= svc.error_rate_threshold_pct)
    )

    if verification_passed:
        # Resolve open anomaly/threshold alerts & linked incident when verified healthy
        open_alerts = list(
            db.scalars(
                select(Alert).where(Alert.service_id == svc.id, Alert.status == "open")
            )
        )
        now = datetime.now(UTC)
        for al in open_alerts:
            al.status = "resolved"
            al.resolved_at = now
        if approval.incident_id:
            inc = db.get(Incident, approval.incident_id)
            if inc and inc.status != "resolved":
                inc.status = "resolved"
                inc.resolved_at = now

    approval.status = "executed"
    action = RecoveryAction(
        project_id=svc.project_id,
        approval_id=approval.id,
        service_id=svc.id,
        executed_by=user.id,
        action_type=approval.action_type,
        status=exec_status,
        pre_check_json=pre_check,
        post_check_json=post_check,
        verification_passed=verification_passed,
        details=details,
    )
    db.add(action)
    db.add(
        AuditLog(
            organization_id=user.organization_id,
            user_id=user.id,
            action="recovery.execute",
            resource_type="recovery_action",
            resource_id=str(approval.id),
            outcome="success" if verification_passed else "verification_warning",
            details_json={"action_type": approval.action_type, "verification_passed": verification_passed},
        )
    )
    RECOVERY_ACTIONS_TOTAL.labels(
        action_type=approval.action_type,
        outcome="passed" if verification_passed else "unverified",
    ).inc()
    db.commit()
    db.refresh(action)

    await ws_manager.broadcast(
        svc.project_id,
        "recovery_executed",
        {
            "action_id": action.id,
            "service_slug": svc.slug,
            "action_type": action.action_type,
            "verification_passed": verification_passed,
        },
    )
    return action
