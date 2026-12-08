from datetime import timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import Analysis, Entity, User, utcnow
from ..pipeline import chains_for

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("")
def dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Every number comes from the signed-in user's own saved scans."""
    total = (
        db.scalar(
            select(func.count())
            .select_from(Analysis)
            .where(Analysis.user_id == user.id)
        )
        or 0
    )
    by_label = dict(
        db.execute(
            select(Analysis.label, func.count())
            .where(Analysis.user_id == user.id)
            .group_by(Analysis.label)
        ).all()
    )
    since = utcnow() - timedelta(days=13)
    rows = db.execute(
        select(Analysis.created_at).where(
            Analysis.user_id == user.id, Analysis.created_at >= since
        )
    ).all()
    days = {}
    for (dt,) in rows:
        days[dt.date().isoformat()] = days.get(dt.date().isoformat(), 0) + 1
    series = [
        {
            "date": (since + timedelta(days=i)).date().isoformat(),
            "scans": days.get((since + timedelta(days=i)).date().isoformat(), 0),
        }
        for i in range(14)
    ]
    flagged = db.scalars(
        select(Analysis)
        .where(
            Analysis.user_id == user.id, Analysis.label.in_(["high_risk", "suspicious"])
        )
        .order_by(Analysis.created_at.desc())
        .limit(5)
    ).all()
    chains = chains_for(db, user)
    return {
        "total_scans": total,
        "by_label": by_label,
        "daily": series,
        "entities": db.scalar(
            select(func.count()).select_from(Entity).where(Entity.user_id == user.id)
        )
        or 0,
        "chains": len(chains),
        "likely_coordinated": sum(c["status"] == "likely_coordinated" for c in chains),
        "recent_flagged": [
            {
                "id": a.id,
                "kind": a.kind,
                "label": a.label,
                "preview": a.input_preview,
                "created_at": a.created_at,
            }
            for a in flagged
        ],
        "history_saved": user.save_history,
    }
