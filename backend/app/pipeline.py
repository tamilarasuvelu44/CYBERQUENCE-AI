"""The full scan pipeline, in the order from the project brief:
MultiScan -> IdentityGraph -> ThreatChain -> Consequence AI -> Evidence Engine -> Safety Action Engine.
All data access is scoped to ONE user; nothing is ever linked across users."""

import hashlib
import re
import uuid
from datetime import UTC

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .audit import audit
from .config import settings
from .models import (
    Analysis,
    AnalysisEntity,
    ConsentRecord,
    DismissedLink,
    Entity,
    TrustedContact,
    User,
    utcnow,
)
from .integrations import cloudflare_text_analysis
from .modules.consequence.assess import assess, health_context
from .modules.identity.entities import extract_amounts, extract_entities
from .modules.identity.graph import (
    Event,
    Trusted,
    claim_relationships,
    identity_indicators,
)
from .modules.multiscan import analyze_email, analyze_text, analyze_url
from .modules.multiscan.email_parser import parse_email
from .modules.multiscan.fusion import SOURCES, fuse
from .modules.safety.actions import recommend
from .modules.threatchain.chain import build_chains

MAX_EVENTS = 300


def _aware(dt):
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def _preview(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()[:150]


def load_trusted(db: Session, user: User) -> list[Trusted]:
    return [
        Trusted(t.org, t.kind, t.value)
        for t in db.scalars(
            select(TrustedContact).where(TrustedContact.user_id == user.id)
        )
    ]


def load_events(db: Session, user: User, limit: int = MAX_EVENTS) -> list[Event]:
    rows = db.scalars(
        select(Analysis)
        .where(Analysis.user_id == user.id)
        .order_by(Analysis.created_at.desc())
        .limit(limit)
    ).all()
    if not rows:
        return []
    ids = [r.id for r in rows]
    ents: dict[str, list[tuple[str, str, str]]] = {}
    q = (
        select(
            AnalysisEntity.analysis_id,
            Entity.type,
            Entity.value,
            AnalysisEntity.snippet,
        )
        .join(Entity, Entity.id == AnalysisEntity.entity_id)
        .where(AnalysisEntity.analysis_id.in_(ids), Entity.user_id == user.id)
    )
    for aid, t, v, snip in db.execute(q):
        ents.setdefault(aid, []).append((t, v, snip))
    return [
        Event(
            id=r.id,
            kind=r.kind,
            created_at=_aware(r.created_at),
            label=r.label,
            risk=r.risk_score,
            preview=r.input_preview,
            strong_ids={
                i["id"] for i in r.result.get("indicators", []) if i.get("strong")
            },
            entities=ents.get(r.id, []),
        )
        for r in rows
    ]


def trusted_ignore(trusted: list[Trusted]) -> set[tuple[str, str]]:
    return {(t.kind, t.value) for t in trusted}


def load_dismissed(db: Session, user: User) -> set[frozenset]:
    return {
        frozenset((d.a_id, d.b_id))
        for d in db.scalars(
            select(DismissedLink).where(DismissedLink.user_id == user.id)
        )
    }


def chains_for(db: Session, user: User) -> list[dict]:
    return build_chains(
        load_events(db, user),
        trusted_ignore(load_trusted(db, user)),
        dismissed=load_dismissed(db, user),
    )


def find_chain(db: Session, user: User, analysis_id: str) -> dict | None:
    return next(
        (c for c in chains_for(db, user) if analysis_id in c["event_ids"]), None
    )


def _cloudflare_consent(db: Session, user: User) -> bool:
    consent = db.scalars(
        select(ConsentRecord)
        .where(
            ConsentRecord.user_id == user.id,
            ConsentRecord.purpose == "cloud_storage",
        )
        .order_by(ConsentRecord.created_at.desc())
        .limit(1)
    ).first()
    return bool(consent and consent.granted)


def cleanup_orphans(db: Session, user_id: int | None = None) -> None:
    """Remove entities that no remaining scan mentions."""
    linked = select(AnalysisEntity.entity_id)
    q = delete(Entity).where(Entity.id.not_in(linked))
    if user_id is not None:
        q = q.where(Entity.user_id == user_id)
    db.execute(q)
    live = select(Analysis.id)
    db.execute(
        delete(DismissedLink).where(
            DismissedLink.a_id.not_in(live) | DismissedLink.b_id.not_in(live)
        )
    )
    db.commit()


def _store_entities(db: Session, user: User, analysis: Analysis, found) -> None:
    for f in found:
        ent = db.scalar(
            select(Entity).where(
                Entity.user_id == user.id,
                Entity.type == f.type,
                Entity.value == f.value,
            )
        )
        if not ent:
            ent = Entity(
                id=str(uuid.uuid4()), user_id=user.id, type=f.type, value=f.value[:255]
            )
            db.add(ent)
            db.flush()
        db.add(
            AnalysisEntity(analysis_id=analysis.id, entity_id=ent.id, snippet=f.snippet)
        )


def enrich(
    result: dict, facts: dict, chain: dict | None, analysis_id: str | None
) -> dict:
    """Consequence AI + Safety Action Engine. Sections are stored inside the result so reports work even for unsaved scans."""
    hard = bool(
        chain
        and any(
            l["strength"] == "strong" and analysis_id in (l["a"], l["b"])
            for l in chain["links"]
        )
    )
    cons = assess(result, facts, chain_has_hard_link=hard)
    result["consequence"] = cons
    result["safety"] = recommend(result, cons, chain, facts)
    if chain:
        result["chain_summary"] = {
            "id": chain["id"],
            "status": chain["status"],
            "events": len(chain["event_ids"]),
            "individual_max_score": chain["individual_max_score"],
            "connected_score": chain["connected_score"],
        }
    return result


def run_scan(
    db: Session,
    user: User,
    kind: str,
    raw: str,
    *,
    flags=None,
    qr_urls=None,
    ocr_confidence=None,
    language=None,
) -> tuple[Analysis, bool]:
    """kind: text | url | email | image | pdf | audio. Returns (analysis, saved)."""
    qr_urls = qr_urls or []
    email_from = None
    if kind == "email":
        p = parse_email(raw)
        text, email_from, preview = (
            (p["subject"] + "\n" + p["body"]),
            (p["from_name"], p["from_addr"]),
            "Email: " + (p["subject"] or raw),
        )
    elif kind in ("image", "pdf", "audio", "document"):
        text, preview = (
            raw,
            f"{SOURCES[kind]}: {raw.strip() or (qr_urls[0] if qr_urls else '')}",
        )
    else:
        text, preview = raw, raw

    found = extract_entities(text, extra_urls=qr_urls, email_from=email_from)
    tuples = [(f.type, f.value, f.snippet) for f in found]
    rels = claim_relationships(tuples, load_trusted(db, user))
    extra = identity_indicators(rels)

    if kind == "text":
        result = analyze_text(raw, extra_indicators=extra)
    elif kind == "url":
        result = analyze_url(raw)
    elif kind == "email":
        result = analyze_email(raw, extra_indicators=extra)
    else:
        result = fuse(
            kind,
            raw,
            flags or [],
            qr_urls,
            ocr_confidence,
            language,
            extra_indicators=extra,
        )

    if kind in ("text", "email") and _cloudflare_consent(db, user):
        cloud_result = cloudflare_text_analysis(text)
        if cloud_result is not None:
            actual_model = cloud_result.pop("_model", settings.cloudflare_ai_model)
            result["cloudflare_ai"] = {
                "provider": "cloudflare-workers-ai",
                "model": actual_model,
                "analysis": cloud_result,
            }
            result["model_version"] = (
                result["model_version"][:60] + " + cloudflare-workers-ai"
            )[:80]

    facts = {
        "amounts_inr": extract_amounts(text),
        "health_context": health_context(text),
    }
    result["identity"] = {"relationships": rels}
    result["facts"] = facts

    row = Analysis(
        id=str(uuid.uuid4()),
        user_id=user.id,
        kind=kind,
        input_preview=_preview(preview),
        input_sha256=hashlib.sha256(
            (raw + "|" + "|".join(qr_urls)).encode("utf-8", "replace")
        ).hexdigest(),
        label=result["label"],
        risk_score=result["risk_score"],
        result=result,
        model_version=result["model_version"][:80],
        created_at=utcnow(),
    )
    if not user.save_history:
        enrich(result, facts, None, None)
        return row, False

    db.add(row)
    db.flush()
    _store_entities(db, user, row, found)
    db.commit()
    chain = find_chain(db, user, row.id)
    row.result = enrich(
        dict(result), facts, chain, row.id
    )  # new dict so SQLAlchemy sees the JSON change
    db.commit()
    db.refresh(row)
    audit(db, "scan_created", user.id, None, kind)
    return row, True
