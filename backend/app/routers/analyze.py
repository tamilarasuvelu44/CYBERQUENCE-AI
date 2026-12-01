import hashlib
import re

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..limiter import limiter
from ..models import Analysis, User
from ..modules.multiscan import analyze_email, analyze_text, analyze_url
from ..modules.multiscan.fusion import SOURCES, fuse
from ..schemas import AnalysisOut, EmailIn, HistoryItem, MultimodalIn, TextIn, UrlIn

router = APIRouter(prefix="/api", tags=["analysis"])


def _preview(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()[:150]


def _save(db: Session, user: User, kind: str, raw: str, preview: str, result: dict) -> Analysis:
    row = Analysis(user_id=user.id, kind=kind, input_preview=preview,
                   input_sha256=hashlib.sha256(raw.encode("utf-8", "replace")).hexdigest(),
                   label=result["label"], risk_score=result["risk_score"], result=result,
                   model_version=result["model_version"][:80])
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def _out(row: Analysis) -> AnalysisOut:
    return AnalysisOut(id=row.id, kind=row.kind, label=row.label, risk_score=row.risk_score,
                       created_at=row.created_at, result=row.result)


@router.post("/analyze/text", response_model=AnalysisOut)
@limiter.limit("30/minute")
def scan_text(request: Request, data: TextIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _out(_save(db, user, "text", data.text, _preview(data.text), analyze_text(data.text)))


@router.post("/analyze/url", response_model=AnalysisOut)
@limiter.limit("30/minute")
def scan_url(request: Request, data: UrlIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _out(_save(db, user, "url", data.url, _preview(data.url), analyze_url(data.url)))


@router.post("/analyze/email", response_model=AnalysisOut)
@limiter.limit("20/minute")
def scan_email(request: Request, data: EmailIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    result = analyze_email(data.raw)
    subj = result.get("email_meta", {}).get("subject") or data.raw
    return _out(_save(db, user, "email", data.raw, _preview("Email: " + subj), result))


@router.post("/analyze/multimodal", response_model=AnalysisOut)
@limiter.limit("30/minute")
def scan_multimodal(request: Request, data: MultimodalIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    result = fuse(data.source, data.text, data.flags, data.qr_urls, data.ocr_confidence, data.language)
    raw = data.text + "|" + "|".join(data.qr_urls)
    return _out(_save(db, user, data.source, raw, _preview(f"{SOURCES[data.source]}: {data.text or data.qr_urls[0]}"), result))


@router.get("/history", response_model=list[HistoryItem])
def history(label: str | None = None, kind: str | None = None, limit: int = Query(50, ge=1, le=200),
            user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = select(Analysis).where(Analysis.user_id == user.id)  # always scoped to the current user
    if label:
        q = q.where(Analysis.label == label)
    if kind:
        q = q.where(Analysis.kind == kind)
    return db.scalars(q.order_by(Analysis.created_at.desc()).limit(limit)).all()


def _owned(db: Session, user: User, analysis_id: str) -> Analysis:
    row = db.get(Analysis, analysis_id)
    if not row or row.user_id != user.id:
        raise HTTPException(404, "Not found")  # same response for 'missing' and 'someone else's'
    return row


@router.get("/history/{analysis_id}", response_model=AnalysisOut)
def history_detail(analysis_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _out(_owned(db, user, analysis_id))


@router.delete("/history/{analysis_id}", status_code=204)
def history_delete(analysis_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(_owned(db, user, analysis_id))
    db.commit()
