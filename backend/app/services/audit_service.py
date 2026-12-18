import logging
from typing import Optional
from sqlalchemy.orm import Session
from backend.app.models.audit_log import AdminAuditLog
from backend.app.models.user import User

logger = logging.getLogger("prashant_group.audit")


def record_admin_audit(
    db: Session,
    admin: Optional[User],
    action: str,
    target_type: Optional[str] = None,
    target_id: Optional[str] = None,
    details: Optional[str] = None,
    ip_address: Optional[str] = None,
) -> None:
    """Append an immutable audit log entry for an administrative action."""
    try:
        entry = AdminAuditLog(
            admin_user_id=admin.id if admin else None,
            admin_email=admin.email if admin else "system",
            action=action,
            target_type=target_type,
            target_id=str(target_id) if target_id is not None else None,
            details=details,
            ip_address=ip_address,
        )
        db.add(entry)
        db.commit()
    except Exception as e:
        logger.error(f"Failed to write admin audit log ({action}): {e}")
        db.rollback()
