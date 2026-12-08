import logging

from fastapi import Request
from sqlalchemy.orm import Session

from .models import AuditEvent
from .security import hash_ip

logger = logging.getLogger("cyberquence.audit")


def audit(
    db: Session,
    event: str,
    user_id: int | None = None,
    request: Request | None = None,
    detail: str = "",
) -> None:
    """Record a security/privacy event. Never pass message content as `detail`."""
    try:
        ip = request.client.host if request is not None and request.client else ""
        db.add(
            AuditEvent(
                user_id=user_id,
                event=event,
                detail=detail[:200],
                ip_hash=hash_ip(ip) if ip else "",
            )
        )
        db.commit()
    except Exception:  # auditing must never break the user's request
        db.rollback()
        logger.exception("audit write failed")
