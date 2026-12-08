import re

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..audit import audit
from ..database import get_db
from ..deps import get_current_user
from ..models import TrustedContact, User
from ..modules.identity.entities import normalise_phone
from ..modules.identity.graph import build_graph
from ..modules.multiscan.url_features import registrable_domain
from ..pipeline import load_events, load_trusted, trusted_ignore
from ..schemas import TrustedIn, TrustedOut

router = APIRouter(prefix="/api/identity", tags=["identitygraph"])
MAX_TRUSTED = 100


def _norm(kind: str, value: str) -> str:
    v = value.strip().lower()
    if kind == "domain":
        v = re.sub(r"^https?://", "", v).split("/")[0]
        return registrable_domain(v)
    if kind == "phone":
        return normalise_phone(v)
    return v


@router.get("/graph")
def graph(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Relationship graph of YOUR saved scans: events, identifiers, claimed organisations and claim-vs-contact checks."""
    trusted = load_trusted(db, user)
    g = build_graph(load_events(db, user), trusted, trusted_ignore(trusted))
    g["legend"] = {
        "status": {
            "matches_user_trusted_record": "Matches a contact you recorded as official (user-supplied, not independently verified)",
            "conflicts_with_user_trusted_record": "Differs from the contact you recorded as official",
            "consistent_with_builtin_domain_list": "On this tool's short built-in list of official domains (not verification)",
            "inconsistent_with_builtin_domain_list": "Not on the built-in list (the list is incomplete; not proof)",
            "unverified": "Nothing available to compare against",
        }
    }
    return g


@router.get("/trusted", response_model=list[TrustedOut])
def list_trusted(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.scalars(
        select(TrustedContact)
        .where(TrustedContact.user_id == user.id)
        .order_by(TrustedContact.created_at.desc())
    ).all()


@router.post("/trusted", response_model=TrustedOut, status_code=201)
def add_trusted(
    request: Request,
    data: TrustedIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if len(user.trusted_contacts) >= MAX_TRUSTED:
        raise HTTPException(409, f"Limit of {MAX_TRUSTED} trusted contacts reached")
    row = TrustedContact(
        user_id=user.id,
        org=data.org.strip().lower(),
        kind=data.kind,
        value=_norm(data.kind, data.value),
        note=data.note.strip(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    audit(db, "trusted_contact_added", user.id, request, data.kind)
    return row


@router.delete("/trusted/{item_id}", status_code=204)
def delete_trusted(
    request: Request,
    item_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = db.get(TrustedContact, item_id)
    if not row or row.user_id != user.id:
        raise HTTPException(404, "Not found")
    db.delete(row)
    db.commit()
    audit(db, "trusted_contact_deleted", user.id, request)
