"""Settings, safe configuration summary, and audit log routes."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.db.models import AuditLog, User
from app.db.session import get_db

router = APIRouter(prefix="/api/v1/settings", tags=["Settings & Audit"])


@router.get("/config")
def get_safe_config(_user: User = Depends(get_current_user)) -> dict[str, object]:
    return get_settings().safe_summary()


@router.get("/audit-logs")
def list_audit_logs(
    limit: int = Query(default=60, ge=1, le=200),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    rows = list(
        db.scalars(
            select(AuditLog)
            .where(AuditLog.organization_id == user.organization_id)
            .order_by(desc(AuditLog.created_at))
            .limit(limit)
        )
    )
    return [
        {
            "id": r.id,
            "user_id": r.user_id,
            "action": r.action,
            "resource_type": r.resource_type,
            "resource_id": r.resource_id,
            "outcome": r.outcome,
            "ip_address": r.ip_address,
            "details": r.details_json,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]
