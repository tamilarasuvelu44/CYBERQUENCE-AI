"""Retention enforcement. Run automatically in the background, or manually:  python -m app.maintenance"""

import asyncio
import logging
from datetime import timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .audit import audit
from .config import settings
from .database import SessionLocal
from .models import Analysis, AuditEvent, User, utcnow
from .pipeline import cleanup_orphans

logger = logging.getLogger("cyberquence.maintenance")


def purge_expired(db: Session) -> dict:
    now, scans = utcnow(), 0
    for days in db.scalars(select(User.retention_days).distinct()).all():
        ids = select(User.id).where(User.retention_days == days)
        res = db.execute(
            delete(Analysis).where(
                Analysis.user_id.in_(ids),
                Analysis.created_at < now - timedelta(days=days),
            )
        )
        scans += res.rowcount or 0
    res = db.execute(
        delete(AuditEvent).where(
            AuditEvent.created_at < now - timedelta(days=settings.audit_retention_days)
        )
    )
    events = res.rowcount or 0
    db.commit()
    cleanup_orphans(db)
    if scans or events:
        audit(db, "retention_purge", None, None, f"scans={scans} audit={events}")
    return {"scans_deleted": scans, "audit_deleted": events}


def _run_once() -> None:
    with SessionLocal() as db:
        logger.info("retention purge: %s", purge_expired(db))


async def purge_loop() -> None:
    while True:
        try:
            await asyncio.to_thread(_run_once)
        except Exception:
            logger.exception("retention purge failed")
        await asyncio.sleep(settings.purge_interval_hours * 3600)


if __name__ == "__main__":
    from .logging_config import setup_logging

    setup_logging()
    _run_once()
