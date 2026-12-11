import re
from datetime import datetime
from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)


class RegisterIn(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=10, max_length=128)
    accept_terms: bool

    @field_validator("password")
    @classmethod
    def strong_password(cls, v: str) -> str:
        if not (re.search(r"[A-Za-z]", v) and re.search(r"\d", v)):
            raise ValueError("Password must contain letters and digits")
        return v

    @field_validator("accept_terms")
    @classmethod
    def must_accept(cls, v: bool) -> bool:
        if not v:
            raise ValueError("You must accept the privacy terms to register")
        return v


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    full_name: str
    role: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class TextIn(BaseModel):
    text: str = Field(min_length=1, max_length=10_000)


class UrlIn(BaseModel):
    url: str = Field(min_length=1, max_length=2048)


class EmailIn(BaseModel):
    raw: str = Field(min_length=1, max_length=200_000)


class AnalysisOut(BaseModel):
    saved: bool = True
    id: str
    kind: str
    label: str
    risk_score: float | None
    created_at: datetime
    result: dict[str, Any]


class OcrAnalysisOut(BaseModel):
    success: bool
    ocr_status: Literal["completed", "no_text"]
    ocr_engine: str
    extracted_text: str
    detected_urls: list[str]
    suspicious_keywords: list[str]
    threat_type: str
    risk_level: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL", "UNDETERMINED"]
    risk_score: float | None
    confidence: Literal["low", "medium", "high"]
    explanation: str
    recommendations: list[str]
    processing_time_seconds: float
    truncated: bool = False
    analysis: AnalysisOut | None = None


class HistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    kind: str
    label: str
    risk_score: float | None
    input_preview: str
    created_at: datetime


class ExtractOut(BaseModel):
    source: Literal["image", "pdf", "audio", "document"]
    text: str
    text_chars: int
    warnings: list[str] = []
    flags: list[str] = []
    qr_urls: list[str] = []
    ocr_confidence: float | None = None
    page_count: int | None = None
    truncated: bool = False
    language: str | None = None
    engine: str = ""
    processing_time_seconds: float | None = None


class MultimodalIn(BaseModel):
    """The (possibly user-edited) extracted text plus file-level findings from the extraction step."""

    source: Literal["image", "pdf", "audio", "document"]
    text: str = Field(default="", max_length=20_000)
    flags: list[str] = Field(default_factory=list, max_length=10)
    qr_urls: list[str] = Field(default_factory=list, max_length=5)
    ocr_confidence: float | None = Field(default=None, ge=0, le=1)
    language: str | None = Field(default=None, max_length=10)

    @field_validator("qr_urls")
    @classmethod
    def short_urls(cls, v: list[str]) -> list[str]:
        return [u[:2048] for u in v]

    @model_validator(mode="after")
    def need_something(self):
        if not self.text.strip() and not self.qr_urls:
            raise ValueError("Nothing to analyse: no text and no QR code content")
        return self


class PrivacyIn(BaseModel):
    retention_days: Literal[7, 30, 90, 365]
    save_history: bool


class PrivacyOut(PrivacyIn):
    retention_options: list[int] = [7, 30, 90, 365]


class CloudConsentIn(BaseModel):
    granted: bool


class AssistantMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)

    @field_validator("content")
    @classmethod
    def non_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Message cannot be blank")
        return value


class AssistantScanContext(BaseModel):
    label: str = Field(max_length=40)
    risk_score: float | None = Field(default=None, ge=0, le=1)
    summary: str = Field(max_length=1200)
    evidence: list[str] = Field(default_factory=list, max_length=5)
    recommendations: list[str] = Field(default_factory=list, max_length=5)

    @field_validator("summary")
    @classmethod
    def bound_summary(cls, value: str) -> str:
        return value[:1200]

    @field_validator("evidence", "recommendations")
    @classmethod
    def bound_items(cls, values: list[str]) -> list[str]:
        return [value[:300] for value in values[:5]]


class AssistantChatIn(BaseModel):
    messages: list[AssistantMessage] = Field(min_length=1, max_length=10)
    scan_context: AssistantScanContext | None = None

    @model_validator(mode="after")
    def user_turn_last(self):
        if self.messages[-1].role != "user":
            raise ValueError("The latest chat message must be from the user")
        if any(
            left.role == right.role
            for left, right in zip(self.messages, self.messages[1:])
        ):
            raise ValueError("Chat messages must alternate between user and assistant")
        return self


class DeleteAccountIn(BaseModel):
    password: str = Field(min_length=1, max_length=128)
    confirm: Literal["DELETE"]


class TrustedIn(BaseModel):
    org: str = Field(min_length=2, max_length=80)
    kind: Literal["domain", "phone", "email", "upi"]
    value: str = Field(min_length=3, max_length=255)
    note: str = Field(default="", max_length=200)


class TrustedOut(TrustedIn):
    model_config = ConfigDict(from_attributes=True)
    id: str
    created_at: datetime


class ProfileIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)


class PasswordChangeIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=10, max_length=128)

    @field_validator("new_password")
    @classmethod
    def strong(cls, v: str) -> str:
        if not (re.search(r"[A-Za-z]", v) and re.search(r"\d", v)):
            raise ValueError("Password must contain letters and digits")
        return v
