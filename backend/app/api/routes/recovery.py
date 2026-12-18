"""Recovery Orchestrator routes (Module 6)."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_authorized_project, get_authorized_service, require_roles
from app.db.models import Project, RecoveryAction, RecoveryApproval, User
from app.db.session import get_db
from app.schemas import RecoveryDecisionRequest, RecoveryProposalRequest
from app.services.recovery import (
    create_recovery_proposal,
    decide_recovery_proposal,
    execute_approved_recovery,
)

router = APIRouter(prefix="/api/v1/recovery", tags=["Recovery Orchestrator"])


@router.get("/projects/{project_id}/approvals")
def list_approvals(
    project: Project = Depends(get_authorized_project),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    rows = list(
        db.scalars(
            select(RecoveryApproval)
            .where(RecoveryApproval.project_id == project.id)
            .order_by(desc(RecoveryApproval.created_at))
            .limit(50)
        )
    )
    return [
        {
            "id": r.id,
            "project_id": r.project_id,
            "incident_id": r.incident_id,
            "service_id": r.service_id,
            "target_service_slug": r.target_service_slug,
            "action_type": r.action_type,
            "reason": r.reason,
            "rollback_plan": r.rollback_plan,
            "status": r.status,
            "decision_comment": r.decision_comment,
            "requested_by": r.requested_by,
            "approved_by": r.approved_by,
            "decided_at": r.decided_at.isoformat() if r.decided_at else None,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/projects/{project_id}/actions")
def list_recovery_actions(
    project: Project = Depends(get_authorized_project),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    rows = list(
        db.scalars(
            select(RecoveryAction)
            .where(RecoveryAction.project_id == project.id)
            .order_by(desc(RecoveryAction.executed_at))
            .limit(50)
        )
    )
    return [
        {
            "id": a.id,
            "approval_id": a.approval_id,
            "service_id": a.service_id,
            "action_type": a.action_type,
            "status": a.status,
            "verification_passed": a.verification_passed,
            "pre_check": a.pre_check_json,
            "post_check": a.post_check_json,
            "details": a.details,
            "executed_at": a.executed_at.isoformat(),
        }
        for a in rows
    ]


@router.post("/projects/{project_id}/propose", status_code=status.HTTP_201_CREATED)
def propose_recovery(
    project_id: int,
    req: RecoveryProposalRequest,
    user: User = Depends(require_roles("admin", "operator")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    project = get_authorized_project(project_id, user, db)
    svc = get_authorized_service(req.service_id, user, db)
    if svc.project_id != project.id:
        raise HTTPException(status_code=400, detail="Service does not belong to project")

    ap = create_recovery_proposal(
        db=db,
        svc=svc,
        user=user,
        action_type=req.action_type,
        reason=req.reason,
        rollback_plan=req.rollback_plan,
        incident_id=req.incident_id,
    )
    return {
        "id": ap.id,
        "status": ap.status,
        "action_type": ap.action_type,
        "target_service_slug": ap.target_service_slug,
    }


@router.post("/approvals/{approval_id}/decide")
def decide_approval(
    approval_id: int,
    req: RecoveryDecisionRequest,
    user: User = Depends(require_roles("admin", "operator")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    ap = db.get(RecoveryApproval, approval_id)
    if ap is None:
        raise HTTPException(status_code=404, detail="Recovery approval not found")
    get_authorized_project(ap.project_id, user, db)

    updated = decide_recovery_proposal(db, ap, user, req.decision, req.comment)
    return {
        "id": updated.id,
        "status": updated.status,
        "decided_at": updated.decided_at.isoformat() if updated.decided_at else None,
    }


@router.post("/approvals/{approval_id}/execute")
async def execute_approval(
    approval_id: int,
    user: User = Depends(require_roles("admin", "operator")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    ap = db.get(RecoveryApproval, approval_id)
    if ap is None:
        raise HTTPException(status_code=404, detail="Recovery approval not found")
    get_authorized_project(ap.project_id, user, db)

    action = await execute_approved_recovery(db, ap, user)
    return {
        "id": action.id,
        "approval_id": action.approval_id,
        "action_type": action.action_type,
        "status": action.status,
        "verification_passed": action.verification_passed,
        "pre_check": action.pre_check_json,
        "post_check": action.post_check_json,
        "details": action.details,
        "executed_at": action.executed_at.isoformat(),
    }
