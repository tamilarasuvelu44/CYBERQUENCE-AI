from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..audit import audit
from ..database import get_db
from ..deps import get_current_user
from ..models import Analysis, DismissedLink, User
from ..modules.consequence.assess import assess
from ..modules.identity.graph import build_graph
from ..modules.safety.actions import recommend
from ..modules.threatchain.chain import build_chains
from ..pipeline import (
    chains_for,
    load_dismissed,
    load_events,
    load_trusted,
    trusted_ignore,
)

router = APIRouter(prefix="/api/threatchain", tags=["threatchain"])
ORDER = ["unable_to_determine", "low_risk", "suspicious", "high_risk"]


@router.get("")
def list_chains(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Chains are computed live from YOUR saved scans only. A chain id changes if events are added or removed."""
    return [
        {
            k: c[k]
            for k in (
                "id",
                "status",
                "event_ids",
                "individual_max_score",
                "connected_score",
                "span_days",
                "channels",
                "shared_identifiers",
            )
        }
        | {"size": len(c["event_ids"])}
        for c in chains_for(db, user)
    ]


@router.get("/{chain_id}")
def chain_detail(
    chain_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    events = load_events(db, user)
    trusted = load_trusted(db, user)
    chain = next(
        (
            c
            for c in build_chains(
                events, trusted_ignore(trusted), dismissed=load_dismissed(db, user)
            )
            if c["id"] == chain_id
        ),
        None,
    )
    if not chain:
        raise HTTPException(
            404,
            "Chain not found (it may have changed after scans were added or deleted)",
        )
    members = [e for e in events if e.id in chain["event_ids"]]
    graph = build_graph(members, trusted, trusted_ignore(trusted))
    rows = {
        a.id: a
        for a in db.query(Analysis).filter(
            Analysis.id.in_(chain["event_ids"]), Analysis.user_id == user.id
        )
    }
    seen, inds, amounts, label = set(), [], [], "low_risk"
    health = False
    for eid in chain["event_ids"]:
        r = rows[eid].result
        for i in r["indicators"]:
            if (i["id"], i["evidence"]) not in seen:
                seen.add((i["id"], i["evidence"]))
                inds.append(i)
        amounts += r.get("facts", {}).get("amounts_inr", [])
        health = health or bool(r.get("facts", {}).get("health_context"))
        if ORDER.index(r["label"]) > ORDER.index(label):
            label = r["label"]
    pseudo = {
        "kind": "chain",
        "label": label,
        "indicators": inds,
        "urls": [],
        "source": None,
    }
    facts = {"amounts_inr": sorted(set(amounts))[:5], "health_context": health}
    cons = assess(
        pseudo,
        facts,
        chain_has_hard_link=any(l["strength"] == "strong" for l in chain["links"]),
    )
    return {
        "chain": chain,
        "graph": graph,
        "consequence": cons,
        "safety": recommend(pseudo, cons, chain, facts),
        "comparison": {
            "individual_max_score": chain["individual_max_score"],
            "connected_score": chain["connected_score"],
            "note": "Individual score is the highest single-event score. The connected score also reflects linked identifiers.",
        },
    }


class DismissIn(BaseModel):
    event_a: str = Field(min_length=36, max_length=36)
    event_b: str = Field(min_length=36, max_length=36)


@router.post("/dismiss", status_code=201)
def dismiss_link(
    request: Request,
    data: DismissIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Manual review: tell the system two scans are NOT related. The suggestion will not be made again."""
    a, b = sorted((data.event_a, data.event_b))
    mine = {
        r.id
        for r in db.query(Analysis).filter(
            Analysis.id.in_([a, b]), Analysis.user_id == user.id
        )
    }
    if a == b or {a, b} != mine:
        raise HTTPException(404, "Scans not found")
    if not db.scalar(
        select(DismissedLink).where(
            DismissedLink.user_id == user.id,
            DismissedLink.a_id == a,
            DismissedLink.b_id == b,
        )
    ):
        db.add(DismissedLink(user_id=user.id, a_id=a, b_id=b))
        db.commit()
        audit(db, "chain_link_dismissed", user.id, request)
    return {"dismissed": [a, b]}


@router.get("/dismissed/list")
def list_dismissed(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return [
        {"id": d.id, "a": d.a_id, "b": d.b_id, "created_at": d.created_at}
        for d in db.scalars(
            select(DismissedLink).where(DismissedLink.user_id == user.id)
        )
    ]


@router.delete("/dismissed/{item_id}", status_code=204)
def restore_link(
    request: Request,
    item_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = db.get(DismissedLink, item_id)
    if not row or row.user_id != user.id:
        raise HTTPException(404, "Not found")
    db.delete(row)
    db.commit()
    audit(db, "chain_link_restored", user.id, request)
