from typing import Any, Dict, Optional
from sqlalchemy.orm import Session
from app.models.models import AuditLog, User


def log_audit_event(
    db: Session,
    action: str,
    user: Optional[User] = None,
    resource_type: str = "",
    resource_id: str = "",
    details: Optional[Dict[str, Any]] = None,
    ip_address: str = "",
    status: str = "success",
) -> AuditLog:
    entry = AuditLog(
        user_id=user.id if user else None,
        user_email=user.email if user else "anonymous",
        user_role=user.role.name if (user and user.role) else "anonymous",
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id is not None else "",
        details_json=details or {},
        ip_address=ip_address,
        status=status,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry
