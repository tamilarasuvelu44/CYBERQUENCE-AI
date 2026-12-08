"""Admin endpoints. They expose COUNTS and system state only: admins cannot read users' scan content."""

import importlib.util
import json
from pathlib import Path

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import require_admin
from ..integrations import integration_status
from ..models import Analysis, AuditEvent, User
from ..modules.multiscan import ml

router = APIRouter(
    prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_admin)]
)
EVAL_FILE = Path(__file__).resolve().parents[2] / "ml" / "results" / "text_eval.json"


@router.get("/stats")
def stats(db: Session = Depends(get_db)):
    by_label = dict(
        db.execute(select(Analysis.label, func.count()).group_by(Analysis.label)).all()
    )
    by_kind = dict(
        db.execute(select(Analysis.kind, func.count()).group_by(Analysis.kind)).all()
    )
    return {
        "users": db.scalar(select(func.count()).select_from(User)),
        "analyses": db.scalar(select(func.count()).select_from(Analysis)),
        "by_label": by_label,
        "by_kind": by_kind,
    }


@router.get("/audit")
def audit_log(limit: int = Query(100, ge=1, le=500), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(limit)
    ).all()
    return [
        {
            "id": r.id,
            "event": r.event,
            "user_id": r.user_id,
            "detail": r.detail,
            "ip_hash": r.ip_hash,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.get("/system")
def system(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False
    evaluation = json.loads(EVAL_FILE.read_text()) if EVAL_FILE.exists() else None
    return {
        "environment": settings.environment,
        "database": {"ok": db_ok, "driver": db.bind.dialect.name},
        "ml_model_loaded": ml.load_model() is not None,
        "model_version": ml.model_version(),
        "ocr_installed": importlib.util.find_spec("rapidocr_onnxruntime") is not None,
        "speech_installed": importlib.util.find_spec("faster_whisper") is not None,
        "document_installed": importlib.util.find_spec("docx") is not None,
        "integrations": integration_status(),
        "secure_cookies": settings.secure_cookies,
        "evaluation": evaluation,
    }
