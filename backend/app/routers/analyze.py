from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..audit import audit
from ..database import get_db
from ..deps import get_current_user
from ..limiter import limiter
from ..models import Analysis, User
from ..modules.multiscan import ml as multiscan_ml
from ..pipeline import cleanup_orphans, run_scan
from ..schemas import AnalysisOut, EmailIn, HistoryItem, MultimodalIn, TextIn, UrlIn

router = APIRouter(prefix="/api", tags=["analysis"])


@router.get("/ml/status")
def ml_status(user: User = Depends(get_current_user)):
    return multiscan_ml.status()


def _out(saved_row: tuple[Analysis, bool] | Analysis) -> AnalysisOut:
    row, saved = saved_row if isinstance(saved_row, tuple) else (saved_row, True)
    return AnalysisOut(
        saved=saved,
        id=row.id,
        kind=row.kind,
        label=row.label,
        risk_score=row.risk_score,
        created_at=row.created_at,
        result=row.result,
    )


@router.post("/analyze/text", response_model=AnalysisOut)
@limiter.limit("30/minute")
def scan_text(
    request: Request,
    data: TextIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _out(run_scan(db, user, "text", data.text))


@router.post("/analyze/url", response_model=AnalysisOut)
@limiter.limit("30/minute")
def scan_url(
    request: Request,
    data: UrlIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _out(run_scan(db, user, "url", data.url))


@router.post("/analyze/email", response_model=AnalysisOut)
@limiter.limit("20/minute")
def scan_email(
    request: Request,
    data: EmailIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _out(run_scan(db, user, "email", data.raw))


@router.post("/analyze/multimodal", response_model=AnalysisOut)
@limiter.limit("30/minute")
def scan_multimodal(
    request: Request,
    data: MultimodalIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _out(
        run_scan(
            db,
            user,
            data.source,
            data.text,
            flags=data.flags,
            qr_urls=data.qr_urls,
            ocr_confidence=data.ocr_confidence,
            language=data.language,
        )
    )


@router.get("/history", response_model=list[HistoryItem])
def history(
    label: str | None = None,
    kind: str | None = None,
    q: str | None = Query(None, max_length=100),
    since: datetime | None = None,
    until: datetime | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(Analysis).where(
        Analysis.user_id == user.id
    )  # always scoped to the current user
    if label:
        stmt = stmt.where(Analysis.label == label)
    if kind:
        stmt = stmt.where(Analysis.kind == kind)
    if q:
        stmt = stmt.where(
            Analysis.input_preview.ilike(
                "%" + q.replace("%", "").replace("_", "") + "%"
            )
        )
    if since:
        stmt = stmt.where(Analysis.created_at >= since)
    if until:
        stmt = stmt.where(Analysis.created_at <= until)
    return db.scalars(
        stmt.order_by(Analysis.created_at.desc()).offset(offset).limit(limit)
    ).all()


def _owned(db: Session, user: User, analysis_id: str) -> Analysis:
    row = db.get(Analysis, analysis_id)
    if not row or row.user_id != user.id:
        raise HTTPException(
            404, "Not found"
        )  # same response for 'missing' and 'someone else's'
    return row


@router.get("/history/{analysis_id}", response_model=AnalysisOut)
def history_detail(
    analysis_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _out(_owned(db, user, analysis_id))


@router.delete("/history/{analysis_id}", status_code=204)
def history_delete(
    request: Request,
    analysis_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.delete(_owned(db, user, analysis_id))
    db.commit()
    cleanup_orphans(db, user.id)
    audit(db, "scan_deleted", user.id, request)
