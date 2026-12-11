"""Privacy-gated, non-persistent cybersecurity Q&A assistant."""

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import get_current_user
from ..integrations import cloudflare_chat_completion
from ..limiter import limiter
from ..models import ConsentRecord, User
from ..schemas import AssistantChatIn

router = APIRouter(prefix="/api/assistant", tags=["assistant"])

SYSTEM_PROMPT = (
    "You are CYBERQUENCE AI, a friendly cybersecurity help assistant. Answer the user's "
    "actual question directly in plain language, ask a brief follow-up when essential, "
    "and give practical defensive steps. Help explain scan findings when provided. "
    "Do not claim to have opened links, verified identities, checked certificates, or "
    "looked up live threat intelligence unless the tool result explicitly says so. "
    "Do not ask for passwords, one-time codes, payment details, or private keys. "
    "For harmful cybersecurity requests, decline actionable abuse and redirect to "
    "safe defensive guidance. Keep replies concise and distinguish evidence from advice."
)


@router.post("/chat")
@limiter.limit("12/minute")
def chat(
    request: Request,
    data: AssistantChatIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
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
    if not consent or not consent.granted:
        raise HTTPException(
            403,
            "Enable Cloud AI consent before sending messages to the assistant.",
        )
    if not settings.cloudflare_account_id or not settings.cloudflare_api_token:
        raise HTTPException(503, "The AI assistant is not configured on the server yet.")

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.extend(
        {"role": item.role, "content": item.content}
        for item in data.messages[-10:]
    )
    answer = cloudflare_chat_completion(messages)
    if answer is None:
        raise HTTPException(
            503,
            "The AI service did not return a reply. Please try again in a moment.",
        )
    return {
        "reply": answer["content"],
        "provider": "cloudflare-workers-ai",
        "model": answer["model"],
        "stored": False,
    }
