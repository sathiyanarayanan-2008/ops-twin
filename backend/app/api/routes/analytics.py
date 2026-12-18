"""Cost and Performance Analytics routes (Module 7)."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_authorized_project
from app.db.models import Project
from app.db.session import get_db
from app.services.analytics import compute_project_analytics

router = APIRouter(prefix="/api/v1/analytics", tags=["Cost & Performance Analytics"])


@router.get("/projects/{project_id}")
def get_project_analytics(
    project: Project = Depends(get_authorized_project),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return compute_project_analytics(db, project)
