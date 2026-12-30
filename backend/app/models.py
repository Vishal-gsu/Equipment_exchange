from datetime import datetime, timezone

from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Institute(Base):
    __tablename__ = "institutes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False, unique=True)
    address: Mapped[str] = mapped_column(String(240), nullable=False, default="")
    city: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    state: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    institute_id: Mapped[int] = mapped_column(ForeignKey("institutes.id"), nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(160), nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    phone: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    position: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    # IN is the institute admin. Everyone else is a member until a duty is assigned.
    entity: Mapped[str] = mapped_column(String(8), nullable=False, default="member")
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=true())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    id_card_stored: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    id_card_mime: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    id_card_name: Mapped[str] = mapped_column(String(200), nullable=False, default="")

    institute: Mapped[Institute] = relationship()

    __table_args__ = (CheckConstraint("entity IN ('IN', 'member')", name="users_entity_chk"),)


class AuthSession(Base):
    __tablename__ = "auth_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Invite(Base):
    __tablename__ = "invites"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    institute_id: Mapped[int] = mapped_column(ForeignKey("institutes.id"), nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    phone: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    invited_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Duty(Base):
    __tablename__ = "duties"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    institute_id: Mapped[int] = mapped_column(ForeignKey("institutes.id"), nullable=False)
    role_code: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="active")
    assigned_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        UniqueConstraint("user_id", "institute_id", "role_code", name="duties_once"),
        CheckConstraint("role_code IN ('NODAL', 'CUSTODIAN')", name="duties_role_chk"),
        CheckConstraint("status IN ('active', 'inactive')", name="duties_status_chk"),
        Index("duties_institute_role", "institute_id", "role_code", "status"),
    )


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class CatalogModel(Base):
    """One kind of instrument inside a category. Names are matched after folding."""

    __tablename__ = "catalog_models"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    name_key: Mapped[str] = mapped_column(String(160), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        UniqueConstraint("category_id", "name_key", name="catalog_models_name_once"),
    )


class CatalogDecision(Base):
    """A typed instrument name the portal has already accepted or refused."""

    __tablename__ = "catalog_decisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    name_key: Mapped[str] = mapped_column(String(160), nullable=False)
    allowed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    reason: Mapped[str] = mapped_column(String(400), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        UniqueConstraint("category_id", "name_key", name="catalog_decisions_name_once"),
    )


class CatalogPart(Base):
    __tablename__ = "catalog_parts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    catalog_model_id: Mapped[int] = mapped_column(ForeignKey("catalog_models.id"), nullable=False, index=True)
    part_name: Mapped[str] = mapped_column(String(120), nullable=False)
    part_key: Mapped[str] = mapped_column(String(120), nullable=False)

    __table_args__ = (
        UniqueConstraint("catalog_model_id", "part_key", name="catalog_parts_name_once"),
    )


class Equipment(Base):
    __tablename__ = "equipment"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    institution_id: Mapped[int] = mapped_column(ForeignKey("institutes.id"), nullable=False)
    custodian_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), nullable=False)
    equipment_name: Mapped[str] = mapped_column(String(160), nullable=False)
    original_brand: Mapped[str] = mapped_column(String(120), nullable=False)
    original_model: Mapped[str] = mapped_column(String(120), nullable=False)
    instrument_revision: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    serial_number: Mapped[str] = mapped_column(String(120), nullable=False)
    local_asset_number: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    operational_status: Mapped[str] = mapped_column(String(32), nullable=False)
    working_condition: Mapped[str] = mapped_column(String(32), nullable=False)
    consolidation_opt_in: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    catalog_model_id: Mapped[int | None] = mapped_column(ForeignKey("catalog_models.id"), nullable=True)
    # False means the instrument stays at this institute. It is not a listing.
    offered: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=true())
    # offer: parts can be listed. need: the institute holds it and is asking for a spare.
    record_kind: Mapped[str] = mapped_column(String(16), nullable=False, default="offer", server_default="offer")
    publication_status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    review_status: Mapped[str] = mapped_column(String(16), nullable=False, default="allowed")
    review_note: Mapped[str] = mapped_column(String(1000), nullable=False, default="")
    # Public listing fields only. Serials, phones, and PDF bodies stay out.
    review_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    reviewed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    __table_args__ = (
        UniqueConstraint("institution_id", "serial_number", name="equipment_institute_serial"),
        CheckConstraint(
            "operational_status IN ('down', 'condemned', 'operational')",
            name="equipment_operational_chk",
        ),
        CheckConstraint(
            "working_condition IN ('fully_working', 'partially_working', 'not_working')",
            name="equipment_working_chk",
        ),
        CheckConstraint(
            "publication_status IN ('draft', 'approved', 'rejected')",
            name="equipment_publication_chk",
        ),
        CheckConstraint("record_kind IN ('offer', 'need')", name="equipment_record_kind_chk"),
        CheckConstraint(
            "review_status IN ('pending', 'allowed', 'held', 'refused')",
            name="equipment_review_chk",
        ),
        Index("equipment_institution_status", "institution_id", "publication_status"),
        Index("equipment_directory", "publication_status", "review_status", "offered"),
    )


class EquipmentPart(Base):
    __tablename__ = "equipment_parts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    equipment_id: Mapped[int] = mapped_column(ForeignKey("equipment.id"), nullable=False, index=True)
    part_name: Mapped[str] = mapped_column(String(120), nullable=False)
    catalog_part_id: Mapped[int | None] = mapped_column(ForeignKey("catalog_parts.id"), nullable=True)
    condition_code: Mapped[str] = mapped_column(String(16), nullable=False)
    offered: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=true())
    offer_kind: Mapped[str] = mapped_column(String(16), nullable=False, default="")
    price_inr: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)

    __table_args__ = (
        CheckConstraint(
            "condition_code IN ('working', 'faulty', 'missing')",
            name="equipment_parts_condition_chk",
        ),
        CheckConstraint("offer_kind IN ('', 'sell', 'donate')", name="equipment_parts_offer_chk"),
    )


class EquipmentFile(Base):
    __tablename__ = "equipment_files"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    equipment_id: Mapped[int] = mapped_column(ForeignKey("equipment.id"), nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String(8), nullable=False)
    stored_name: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    original_name: Mapped[str] = mapped_column(String(200), nullable=False)
    mime: Mapped[str] = mapped_column(String(80), nullable=False)
    byte_size: Mapped[int] = mapped_column(Integer, nullable=False)
    extracted_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    uploaded_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        CheckConstraint("kind IN ('image', 'pdf')", name="equipment_files_kind_chk"),
    )


class PartNeed(Base):
    """One part this institute needs for an instrument it holds."""

    __tablename__ = "part_needs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    institution_id: Mapped[int] = mapped_column(ForeignKey("institutes.id"), nullable=False, index=True)
    requested_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    equipment_id: Mapped[int] = mapped_column(ForeignKey("equipment.id"), nullable=False, index=True)
    part_name: Mapped[str] = mapped_column(String(120), nullable=False)
    catalog_part_id: Mapped[int | None] = mapped_column(ForeignKey("catalog_parts.id"), nullable=True)
    note: Mapped[str] = mapped_column(String(1000), nullable=False)
    notify: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="open")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        CheckConstraint("status IN ('open', 'withdrawn', 'closed', 'fulfilled')", name="part_needs_status_chk"),
        Index("part_needs_open", "status", "institution_id"),
    )


class MatchNotice(Base):
    """Outbox row for a person who asked to be told when a listing matches."""

    __tablename__ = "match_notices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    need_id: Mapped[int] = mapped_column(ForeignKey("part_needs.id"), nullable=False)
    equipment_id: Mapped[int] = mapped_column(ForeignKey("equipment.id"), nullable=False)
    part_name: Mapped[str] = mapped_column(String(120), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        UniqueConstraint("need_id", "equipment_id", name="match_notices_once"),
    )


class Notification(Base):
    """In-app notice. href is the page that opens when it is clicked."""

    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    body: Mapped[str] = mapped_column(String(400), nullable=False, default="")
    href: Mapped[str] = mapped_column(String(200), nullable=False)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class LlmCall(Base):
    """One model opportunity: a live call, or a stored answer used again."""

    __tablename__ = "llm_calls"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    purpose: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    input_key: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    model: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    reused: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class MatchSuggestion(Base):
    """A model comparison that has already been asked, so it is not sent again."""

    __tablename__ = "match_suggestions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    need_id: Mapped[int] = mapped_column(ForeignKey("part_needs.id"), nullable=False)
    equipment_id: Mapped[int] = mapped_column(ForeignKey("equipment.id"), nullable=False)
    accepted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        UniqueConstraint("need_id", "equipment_id", name="match_suggestions_once"),
    )


class Inquiry(Base):
    __tablename__ = "inquiries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    equipment_id: Mapped[int] = mapped_column(ForeignKey("equipment.id"), nullable=False, index=True)
    requesting_institution_id: Mapped[int] = mapped_column(ForeignKey("institutes.id"), nullable=False, index=True)
    requested_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    requester_equipment_id: Mapped[int] = mapped_column(ForeignKey("equipment.id"), nullable=False)
    need_id: Mapped[int | None] = mapped_column(ForeignKey("part_needs.id"), nullable=True, index=True)
    equipment_part_id: Mapped[int | None] = mapped_column(ForeignKey("equipment_parts.id"), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    close_reason: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    request_note: Mapped[str] = mapped_column(String(1000), nullable=False)
    spare_part_name: Mapped[str] = mapped_column(String(120), nullable=False)
    decision_note: Mapped[str] = mapped_column(String(1000), nullable=False, default="")
    decided_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    removed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    waiting_since: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        CheckConstraint(
            "status IN ('institute', 'requested', 'approved', 'refused', 'home_refused', 'chosen', 'closed', 'handed_over', 'expired')",
            name="inquiries_status_chk",
        ),
        Index("inquiries_owner_queue", "equipment_id", "status"),
        Index("inquiries_need_status", "need_id", "status"),
        Index("inquiries_requester_status", "requesting_institution_id", "status"),
    )


Index(
    "inquiries_one_open_part",
    Inquiry.requesting_institution_id,
    Inquiry.equipment_id,
    func.lower(Inquiry.spare_part_name),
    unique=True,
    sqlite_where=Inquiry.status.in_(("institute", "requested")),
    postgresql_where=Inquiry.status.in_(("institute", "requested")),
)


class OtpChallenge(Base):
    __tablename__ = "otp_challenges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    purpose: Mapped[str] = mapped_column(String(16), nullable=False)
    channel: Mapped[str] = mapped_column(String(8), nullable=False)
    destination: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    code_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    payload_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class MailJob(Base):
    __tablename__ = "mail_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    to_address: Mapped[str] = mapped_column(String(160), nullable=False)
    subject: Mapped[str] = mapped_column(String(200), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Declaration(Base):
    """A required unchecked declaration accepted by a signed-in or registering user."""

    __tablename__ = "declarations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    version: Mapped[str] = mapped_column(String(40), nullable=False)
    equipment_id: Mapped[int | None] = mapped_column(ForeignKey("equipment.id"), nullable=True)
    need_id: Mapped[int | None] = mapped_column(ForeignKey("part_needs.id"), nullable=True)
    accepted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    __table_args__ = (
        CheckConstraint(
            "action IN ('register_authority', 'register_terms', 'sell', 'buy')",
            name="declarations_action_chk",
        ),
        Index("declarations_user_action", "user_id", "action", "accepted_at"),
    )


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    actor_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    institute_id: Mapped[int | None] = mapped_column(ForeignKey("institutes.id"), nullable=True)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    details_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
