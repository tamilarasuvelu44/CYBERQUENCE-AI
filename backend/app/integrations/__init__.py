"""Adapter interfaces for services that need EXTERNAL setup. Nothing here is faked:
until a provider is implemented and configured, the feature reports itself as unavailable."""

import os
import hashlib
import json
import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol
from urllib.parse import urlsplit

import httpx

from ..config import settings

logger = logging.getLogger("cyberquence.integrations")


@dataclass(frozen=True)
class IntelResult:
    """What any threat-intelligence provider must return so results stay traceable."""

    provider: str
    indicator: str
    verdict: str  # e.g. "listed" | "not_listed" | "error"
    retrieved_at: datetime
    reference_url: str = ""


class ThreatIntelProvider(Protocol):
    name: str

    def lookup_domain(self, domain: str, timeout: float = 5.0) -> IntelResult: ...


class InferenceBackend(Protocol):
    name: str

    def classify(self, text: str) -> float | None: ...


class UpstashREST:
    def __init__(self) -> None:
        self.url = (
            settings.upstash_redis_rest_url or settings.redis_url
        ).rstrip("/")
        self.token = settings.upstash_redis_rest_token

    @property
    def configured(self) -> bool:
        return bool(
            self.url.startswith(("https://", "http://"))
            and self.token
        )

    def _command(self, *parts: str) -> Any | None:
        if not self.configured:
            return None
        try:
            with httpx.Client(timeout=3.0) as client:
                response = client.post(
                    self.url,
                    headers={
                        "Authorization": f"Bearer {self.token}",
                        "Content-Type": "application/json",
                    },
                    json=list(parts),
                )
                response.raise_for_status()
                body = response.json()
                if body.get("error"):
                    logger.warning("Upstash command returned an error")
                    return None
                return body.get("result")
        except Exception:
            logger.exception("Upstash REST request failed")
            return None

    def get(self, key: str) -> Any | None:
        result = self._command("GET", key)
        if not isinstance(result, str):
            return None
        try:
            return json.loads(result)
        except json.JSONDecodeError:
            return None

    def setex(self, key: str, ttl_seconds: int, value: Any) -> bool:
        result = self._command(
            "SET",
            key,
            json.dumps(value, separators=(",", ":")),
            "EX",
            str(ttl_seconds),
        )
        return result == "OK"

    def fixed_window(
        self,
        key: str,
        limit: int,
        window_seconds: int,
    ) -> bool:
        count = self._command("INCR", key)
        if not isinstance(count, int):
            return True
        if count == 1:
            self._command("EXPIRE", key, str(window_seconds))
        return count <= limit


def public_url_cache_key(url: str) -> str | None:
    if "@" in url:
        return None
    parsed = urlsplit(url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return None
    if parsed.query:
        return None
    canonical = f"{parsed.scheme.lower()}://{parsed.hostname.lower()}"
    if parsed.port:
        canonical += f":{parsed.port}"
    canonical += parsed.path or "/"
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return f"cyberquence:url-analysis:{digest}"


def cloudflare_text_analysis(text: str) -> dict[str, Any] | None:
    if not settings.cloudflare_account_id or not settings.cloudflare_api_token:
        return None
    prompt = (
        "Analyze the following text only for cybersecurity scam indicators. "
        "Do not claim that a URL or file is verified safe. Return a compact JSON "
        "object with keys: suspicious (boolean), risk (low|medium|high), "
        "reasons (array of strings), confidence (low|medium|high).\n\n"
        f"Text:\n{text[:4000]}"
    )
    models = [
        settings.cloudflare_ai_model,
        "@cf/meta/llama-3.1-8b-instruct",
    ]
    for model in dict.fromkeys(m for m in models if m):
        endpoint = (
            "https://api.cloudflare.com/client/v4/accounts/"
            f"{settings.cloudflare_account_id}/ai/run/{model}"
        )
        try:
            with httpx.Client(timeout=8.0) as client:
                response = client.post(
                    endpoint,
                    headers={
                        "Authorization": f"Bearer {settings.cloudflare_api_token}",
                        "Content-Type": "application/json",
                    },
                    json={"messages": [{"role": "user", "content": prompt}]},
                )
                if response.status_code in (403, 404):
                    logger.warning(
                        "Cloudflare model unavailable; trying fallback",
                        extra={"model": model, "status": response.status_code},
                    )
                    continue
                response.raise_for_status()
                body = response.json()
                if not body.get("success"):
                    logger.warning("Cloudflare Workers AI returned success=false")
                    continue
                result = body.get("result")
                if isinstance(result, dict):
                    result["_model"] = model
                    return result
        except Exception:
            logger.exception("Cloudflare Workers AI request failed")
    return None


def cloudflare_chat_completion(messages: list[dict[str, str]]) -> dict[str, Any] | None:
    """Return a Workers AI chat completion, or None when the provider is unavailable."""
    if not settings.cloudflare_account_id or not settings.cloudflare_api_token:
        return None

    endpoint = (
        "https://api.cloudflare.com/client/v4/accounts/"
        f"{settings.cloudflare_account_id}/ai/v1/chat/completions"
    )
    for model in dict.fromkeys(
        m for m in (settings.cloudflare_ai_model, "@cf/meta/llama-3.1-8b-instruct") if m
    ):
        try:
            with httpx.Client(timeout=18.0) as client:
                response = client.post(
                    endpoint,
                    headers={
                        "Authorization": f"Bearer {settings.cloudflare_api_token}",
                        "Content-Type": "application/json",
                    },
                    json={"model": model, "messages": messages, "max_tokens": 500},
                )
                if response.status_code in (403, 404):
                    logger.warning(
                        "Cloudflare chat model unavailable; trying fallback",
                        extra={"model": model, "status": response.status_code},
                    )
                    continue
                response.raise_for_status()
                body = response.json()
                content = body.get("choices", [{}])[0].get("message", {}).get("content")
                if isinstance(content, str) and content.strip():
                    return {"content": content.strip(), "model": model}
        except Exception:
            logger.exception("Cloudflare Workers AI chat request failed")
    return None


upstash = UpstashREST()


def threat_intel_providers() -> list[ThreatIntelProvider]:
    """No provider is implemented in this version. To add one (for example a reputation API that requires a key and
    user consent), implement ThreatIntelProvider, read its key from an environment variable, and return it here.
    Always send only the domain, never message content, and record the provider and retrieval time."""
    return []


def integration_status() -> dict:
    providers = threat_intel_providers()
    return {
        "threat_intel": {
            "available": bool(providers),
            "providers": [p.name for p in providers],
            "note": "No provider implemented. All verdicts are offline heuristics, never external verification.",
        },
        "cloud_inference": {
            "available": bool(
                settings.cloudflare_account_id
                and settings.cloudflare_api_token
            ),
            "active_backend": "cloudflare-workers-ai",
            "note": "Cloud inference is used only after explicit cloud_storage consent.",
            "requested": os.getenv("INFERENCE_BACKEND", "cloudflare"),
        },
        "upstash": {
            "available": upstash.configured,
            "caching": "URL analysis only; URLs with query parameters or credentials are excluded",
            "rate_limiting": "Shared fixed window where configured",
        },
    }
