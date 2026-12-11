from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from ..audit import audit
from ..database import get_db
from ..deps import CSRF_COOKIE, SESSION_COOKIE, get_current_user
from ..limiter import limiter
from ..models import Analysis, AuditEvent, ConsentRecord, Entity, TrustedContact, User, utcnow
from ..schemas import CloudConsentIn, DeleteAccountIn, PrivacyIn, PrivacyOut
from ..security import verify_password

router = APIRouter(prefix="/api/privacy", tags=["privacy"])


@router.get("", response_model=PrivacyOut)
def get_privacy(user: User = Depends(get_current_user)):
    return PrivacyOut(
        retention_days=user.retention_days, save_history=user.save_history
    )


@router.put("", response_model=PrivacyOut)
def set_privacy(
    request: Request,
    data: PrivacyIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user.retention_days, user.save_history = data.retention_days, data.save_history
    db.commit()
    audit(
        db,
        "privacy_updated",
        user.id,
        request,
        f"retention={data.retention_days} save_history={data.save_history}",
    )
    return PrivacyOut(
        retention_days=user.retention_days, save_history=user.save_history
    )


@router.put("/consent/cloud-storage")
def set_cloud_consent(
    request: Request,
    data: CloudConsentIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.add(
        ConsentRecord(
            user_id=user.id,
            purpose="cloud_storage",
            granted=data.granted,
            policy_version="1.0",
            created_at=utcnow(),
        )
    )
    db.commit()
    audit(
        db,
        "cloud_consent_updated",
        user.id,
        request,
        f"granted={data.granted}",
    )
    return {"granted": data.granted}


@router.get("/consent/cloud-ai")
def get_cloud_ai_consent(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    consent = db.scalars(
        select(ConsentRecord)
        .where(
            ConsentRecord.user_id == user.id,
            ConsentRecord.purpose == "cloud_ai",
        )
        .order_by(ConsentRecord.created_at.desc())
        .limit(1)
    ).first()
    return {"granted": bool(consent and consent.granted)}


@router.put("/consent/cloud-ai")
def set_cloud_ai_consent(
    request: Request,
    data: CloudConsentIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.add(
        ConsentRecord(
            user_id=user.id,
            purpose="cloud_ai",
            granted=data.granted,
            policy_version="1.0",
            created_at=utcnow(),
        )
    )
    db.commit()
    audit(db, "assistant_cloud_consent_updated", user.id, request, f"granted={data.granted}")
    return {"granted": data.granted}


@router.get("/export")
@limiter.limit("5/minute")
def export_my_data(
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Everything this system holds about the signed-in user, as a downloadable JSON file."""
    analyses = db.scalars(
        select(Analysis)
        .where(Analysis.user_id == user.id)
        .order_by(Analysis.created_at)
    ).all()
    events = db.scalars(
        select(AuditEvent)
        .where(AuditEvent.user_id == user.id)
        .order_by(AuditEvent.created_at)
    ).all()
    payload = {
        "account": {
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "created_at": user.created_at.isoformat(),
        },
        "settings": {
            "retention_days": user.retention_days,
            "save_history": user.save_history,
        },
        "consents": [
            {
                "purpose": c.purpose,
                "granted": c.granted,
                "policy_version": c.policy_version,
                "at": c.created_at.isoformat(),
            }
            for c in user.consents
        ],
        "analyses": [
            {
                "id": a.id,
                "kind": a.kind,
                "preview": a.input_preview,
                "label": a.label,
                "risk_score": a.risk_score,
                "created_at": a.created_at.isoformat(),
                "result": a.result,
            }
            for a in analyses
        ],
        "identifiers": [
            {"type": e.type, "value": e.value}
            for e in db.scalars(select(Entity).where(Entity.user_id == user.id))
        ],
        "trusted_contacts": [
            {"org": t.org, "kind": t.kind, "value": t.value, "note": t.note}
            for t in db.scalars(
                select(TrustedContact).where(TrustedContact.user_id == user.id)
            )
        ],
        "audit_events": [
            {"event": e.event, "detail": e.detail, "at": e.created_at.isoformat()}
            for e in events
        ],
        "note": "Passwords are stored only as salted bcrypt hashes and are not exportable. Uploaded files are never stored.",
    }
    audit(db, "data_export", user.id, request)
    import json

    return Response(
        json.dumps(payload, indent=2, default=str),
        media_type="application/json",
        headers={
            "Content-Disposition": 'attachment; filename="cyberquence-export.json"'
        },
    )


@router.post("/delete-account", status_code=204)
@limiter.limit("5/minute")
def delete_account(
    request: Request,
    response: Response,
    data: DeleteAccountIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Permanent deletion. Requires the password again. The audit trail is kept but anonymised."""
    if not verify_password(data.password, user.password_hash):
        audit(db, "account_delete_wrong_password", user.id, request)
        raise HTTPException(403, "Incorrect password")
    uid = user.id
    db.execute(update(AuditEvent).where(AuditEvent.user_id == uid).values(user_id=None))
    db.delete(user)  # cascades to consents and analyses
    db.commit()
    audit(db, "account_deleted", None, request)
    response.delete_cookie(SESSION_COOKIE, path="/")
    response.delete_cookie(CSRF_COOKIE, path="/")
