from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy.orm import Session

from ..audit import audit
from ..database import get_db
from ..deps import get_current_user
from ..models import Analysis, User
from ..modules.consequence.assess import assess
from ..modules.evidence.report import build_report, to_html
from ..modules.safety.actions import recommend
from ..pipeline import enrich, find_chain

router = APIRouter(prefix="/api/reports", tags=["reports"])


def _report(db: Session, user: User, analysis_id: str) -> dict:
    row = db.get(Analysis, analysis_id)
    if not row or row.user_id != user.id:
        raise HTTPException(404, "Not found")
    result = dict(row.result)
    chain = find_chain(db, user, row.id)       # live: reflects scans added after this one
    if "consequence" not in result:            # scans saved by older versions
        enrich(result, result.get("facts", {}), chain, row.id)
    return build_report(row.id, row.created_at, result, chain)


@router.get("/{analysis_id}")
def get_report(analysis_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    r = _report(db, user, analysis_id)
    return {k: v for k, v in r.items() if k != "markdown"}


@router.get("/{analysis_id}/export")
def export_report(request: Request, analysis_id: str, format: str = Query("md", pattern="^(md|html)$"),
                  user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    r = _report(db, user, analysis_id)
    audit(db, "report_export", user.id, request, format)
    if format == "html":
        body, mt, ext = to_html(r), "text/html; charset=utf-8", "html"
    else:
        body, mt, ext = r["markdown"], "text/markdown; charset=utf-8", "md"
    return Response(body, media_type=mt, headers={"Content-Disposition": f'attachment; filename="cyberquence-report.{ext}"',
                                                   "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'"})
