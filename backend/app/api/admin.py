import platform
import sys
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, require_roles
from app.api.serializers import serialize_user
from app.core.config import settings
from app.ml.inference_service import get_model_diagnostics
from app.models.models import AuditLog, Role, User
from app.schemas import AdminUserUpdate, AuditLogOut, RoleOut, UserOut
from app.utils.audit import log_audit_event

router = APIRouter(prefix="/admin", tags=["Administration"])


@router.get("/users", response_model=List[UserOut])
def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    current_user: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db),
):
    users = db.query(User).order_by(User.id.asc()).offset(skip).limit(limit).all()
    return [UserOut(**serialize_user(u)) for u in users]


@router.put("/users/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    req: AdminUserUpdate,
    current_user: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db),
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")

    if req.role_name:
        role = db.query(Role).filter(Role.name == req.role_name).first()
        if not role:
            raise HTTPException(status_code=400, detail="Invalid role specified.")
        target.role_id = role.id

    if req.full_name is not None:
        target.full_name = req.full_name.strip()
    if req.department is not None:
        target.department = req.department.strip()
    if req.license_number is not None:
        target.license_number = req.license_number.strip()
    if req.is_active is not None:
        target.is_active = req.is_active

    db.commit()
    db.refresh(target)

    log_audit_event(
        db,
        action="admin_user_updated",
        user=current_user,
        resource_type="User",
        resource_id=str(target.id),
        details={"target_email": target.email},
    )

    return UserOut(**serialize_user(target))


@router.get("/roles", response_model=List[RoleOut])
def list_roles(
    current_user: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db),
):
    roles = db.query(Role).all()
    return [RoleOut.model_validate(r) for r in roles]


@router.get("/audit-logs", response_model=List[AuditLogOut])
def list_audit_logs(
    action: Optional[str] = Query(None),
    user_email: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    current_user: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db),
):
    q = db.query(AuditLog)
    if action:
        q = q.filter(AuditLog.action == action)
    if user_email:
        q = q.filter(AuditLog.user_email.ilike(f"%{user_email}%"))

    logs = q.order_by(AuditLog.created_at.desc()).offset(skip).limit(limit).all()
    return [AuditLogOut.model_validate(item) for item in logs]


@router.get("/system-status")
def get_system_diagnostics(
    current_user: User = Depends(require_roles(["admin"])),
):
    model_diag = get_model_diagnostics()
    return {
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "python_version": sys.version,
            "torch_available": True,
        },
        "ai_model": model_diag,
        "config": {
            "project_name": settings.PROJECT_NAME,
            "version": settings.VERSION,
            "device": settings.DEVICE,
            "use_vertex_ai": settings.USE_VERTEX_AI,
            "gcp_project_id": settings.GCP_PROJECT_ID or "Not configured (Local fallback active)",
            "gcs_bucket": settings.GCS_BUCKET_NAME or "Local filesystem storage",
            "gemini_api_configured": bool(settings.GEMINI_API_KEY),
        },
    }
