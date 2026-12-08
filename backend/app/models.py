import uuid
from datetime import UTC, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default="user")  # user | admin
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )
    # privacy settings (Phase 7)
    retention_days: Mapped[int] = mapped_column(Integer, default=90)
    save_history: Mapped[bool] = mapped_column(Boolean, default=True)
    # brute-force protection
    failed_logins: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    consents: Mapped[list["ConsentRecord"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    analyses: Mapped[list["Analysis"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    entities: Mapped[list["Entity"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    trusted_contacts: Mapped[list["TrustedContact"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    dismissed_links: Mapped[list["DismissedLink"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class ConsentRecord(Base):
    """Explicit, auditable consent. One row per consent decision."""

    __tablename__ = "consent_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    purpose: Mapped[str] = mapped_column(
        String(50)
    )  # terms | analysis | cloud_storage | threat_intel
    granted: Mapped[bool] = mapped_column(Boolean)
    policy_version: Mapped[str] = mapped_column(String(20), default="1.0")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )

    user: Mapped[User] = relationship(back_populates="consents")


class Analysis(Base):
    """One scan. Stores only a short preview + hash of the input (data minimisation), plus the explainable result."""

    __tablename__ = "analyses"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[str] = mapped_column(String(20))  # text | url | email
    input_preview: Mapped[str] = mapped_column(String(160))
    input_sha256: Mapped[str] = mapped_column(String(64))
    label: Mapped[str] = mapped_column(String(30), index=True)
    risk_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    result: Mapped[dict] = mapped_column(JSON)
    model_version: Mapped[str] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True
    )

    user: Mapped[User] = relationship(back_populates="analyses")
    links: Mapped[list["AnalysisEntity"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan"
    )


class AuditEvent(Base):
    """Security/privacy audit trail. Never contains message content. IP is stored only as a keyed hash.
    user_id is a plain integer (no foreign key) so the trail survives account deletion, anonymised."""

    __tablename__ = "audit_events"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    event: Mapped[str] = mapped_column(String(50))
    detail: Mapped[str] = mapped_column(String(200), default="")
    ip_hash: Mapped[str] = mapped_column(String(16), default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True
    )


class Entity(Base):
    """An identifier or claim that appeared in a user's saved scans (phone, UPI id, e-mail, domain,
    claimed organisation or person). Per user; never shared between users."""

    __tablename__ = "entities"
    __table_args__ = (
        UniqueConstraint("user_id", "type", "value", name="uq_entity_user_type_value"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    type: Mapped[str] = mapped_column(
        String(20)
    )  # phone | upi | email | domain | org | person
    value: Mapped[str] = mapped_column(String(255))  # normalised
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )

    user: Mapped[User] = relationship(back_populates="entities")
    links: Mapped[list["AnalysisEntity"]] = relationship(
        back_populates="entity", cascade="all, delete-orphan"
    )


class AnalysisEntity(Base):
    """Provenance: which scan mentioned which entity, and the exact snippet it came from."""

    __tablename__ = "analysis_entities"

    analysis_id: Mapped[str] = mapped_column(
        ForeignKey("analyses.id", ondelete="CASCADE"), primary_key=True
    )
    entity_id: Mapped[str] = mapped_column(
        ForeignKey("entities.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    snippet: Mapped[str] = mapped_column(String(160), default="")

    analysis: Mapped[Analysis] = relationship(back_populates="links")
    entity: Mapped[Entity] = relationship(back_populates="links")


class TrustedContact(Base):
    """A contact the USER says they verified through an official channel (e.g. the number printed on their
    bank card). It is user-supplied evidence, not independently verified by this system."""

    __tablename__ = "trusted_contacts"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    org: Mapped[str] = mapped_column(
        String(80)
    )  # lower-case organisation name, e.g. "hdfc"
    kind: Mapped[str] = mapped_column(String(20))  # domain | phone | email | upi
    value: Mapped[str] = mapped_column(String(255))
    note: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )

    user: Mapped[User] = relationship(back_populates="trusted_contacts")


class DismissedLink(Base):
    """The user reviewed a suggested ThreatChain link and said the two scans are NOT related."""

    __tablename__ = "dismissed_links"
    __table_args__ = (
        UniqueConstraint("user_id", "a_id", "b_id", name="uq_dismissed_pair"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    a_id: Mapped[str] = mapped_column(String(36))  # always the smaller id of the pair
    b_id: Mapped[str] = mapped_column(String(36))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )

    user: Mapped[User] = relationship(back_populates="dismissed_links")
