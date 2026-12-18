"""Authentication, registration, and RBAC user management routes."""

import re

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import client_ip, get_current_user, require_roles
from app.core.config import get_settings
from app.core.security import create_access_token, hash_password, verify_password
from app.db.models import AuditLog, Organization, Project, User
from app.db.session import get_db
from app.schemas import LoginRequest, RegisterRequest, TokenOut, UpdateUserRoleRequest, UserOut

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


@router.get("/capabilities")
def auth_capabilities() -> dict[str, object]:
    """Return non-sensitive auth capabilities (gates demo login quick-fill in production)."""
    settings = get_settings()
    return {
        "demo_login_enabled": settings.demo_seed_enabled,
        "environment": settings.environment,
    }


@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register(req: RegisterRequest, request: Request, db: Session = Depends(get_db)) -> TokenOut:
    existing = db.scalar(select(User).where(User.email == req.email.lower()))
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered")

    org: Organization | None = None
    if req.organization_name:
        slug_base = re.sub(r"[^a-z0-9-]+", "-", req.organization_name.lower()).strip("-") or "org"
        slug = slug_base
        counter = 1
        while db.scalar(select(Organization).where(Organization.slug == slug)) is not None:
            counter += 1
            slug = f"{slug_base}-{counter}"
        org = Organization(name=req.organization_name, slug=slug)
        db.add(org)
        db.flush()
        db.add(
            Project(
                organization_id=org.id,
                name="Default Workspace",
                slug="default-workspace",
                environment="development",
                description="Organization workspace created at registration.",
            )
        )
        role = "admin"
    else:
        org = db.scalar(select(Organization).where(Organization.slug == "team-hackers"))
        if org is None:
            org = Organization(name="Team Hackers (Infriqa 2026)", slug="team-hackers")
            db.add(org)
            db.flush()
        role = "operator"

    user = User(
        organization_id=org.id,
        email=req.email.lower(),
        full_name=req.full_name,
        password_hash=hash_password(req.password),
        role=role,
        is_active=True,
    )
    db.add(user)
    db.flush()
    db.add(
        AuditLog(
            organization_id=org.id,
            user_id=user.id,
            action="auth.register",
            resource_type="user",
            resource_id=str(user.id),
            outcome="success",
            ip_address=client_ip(request),
            details_json={"role": role},
        )
    )
    db.commit()
    db.refresh(user)

    token = create_access_token(subject=user.email, user_id=user.id, org_id=user.organization_id, role=user.role)
    return TokenOut(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenOut)
def login(req: LoginRequest, request: Request, db: Session = Depends(get_db)) -> TokenOut:
    user = db.scalar(select(User).where(User.email == req.email.lower()))
    if user is None or not verify_password(req.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User account is disabled")

    db.add(
        AuditLog(
            organization_id=user.organization_id,
            user_id=user.id,
            action="auth.login",
            resource_type="user",
            resource_id=str(user.id),
            outcome="success",
            ip_address=client_ip(request),
            details_json={"email": user.email},
        )
    )
    db.commit()
    token = create_access_token(subject=user.email, user_id=user.id, org_id=user.organization_id, role=user.role)
    return TokenOut(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(user)


@router.get("/users", response_model=list[UserOut])
def list_org_users(
    user: User = Depends(require_roles("admin", "operator")),
    db: Session = Depends(get_db),
) -> list[UserOut]:
    users = list(
        db.scalars(
            select(User).where(User.organization_id == user.organization_id).order_by(User.id)
        )
    )
    return [UserOut.model_validate(u) for u in users]


@router.patch("/users/{target_user_id}/role", response_model=UserOut)
def update_user_role(
    target_user_id: int,
    req: UpdateUserRoleRequest,
    request: Request,
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> UserOut:
    target = db.get(User, target_user_id)
    if target is None or target.organization_id != admin_user.organization_id:
        raise HTTPException(status_code=404, detail="User not found")
    target.role = req.role
    db.add(
        AuditLog(
            organization_id=admin_user.organization_id,
            user_id=admin_user.id,
            action="auth.role_change",
            resource_type="user",
            resource_id=str(target.id),
            outcome="success",
            ip_address=client_ip(request),
            details_json={"new_role": req.role},
        )
    )
    db.commit()
    db.refresh(target)
    return UserOut.model_validate(target)
