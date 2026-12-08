"""Adapter interfaces for services that need EXTERNAL setup. Nothing here is faked:
until a provider is implemented and configured, the feature reports itself as unavailable."""

import os
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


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
            "available": False,
            "active_backend": "local-cpu (scikit-learn)",
            "note": "Optional cloud inference adapter is an interface only; nothing is sent to any cloud AI service.",
            "requested": os.getenv("INFERENCE_BACKEND", "local"),
        },
    }
