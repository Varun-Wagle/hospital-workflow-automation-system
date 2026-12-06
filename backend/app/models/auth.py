from datetime import datetime, timezone
import uuid

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    department: Mapped[str] = mapped_column(String(120), default="General Operations")
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class RolePolicy(Base):
    __tablename__ = "role_policies"

    role: Mapped[str] = mapped_column(String(50), primary_key=True)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    authority_level: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)

    can_view_demographics: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    can_view_medical_history: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_view_insurance: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_view_consent_signatures: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_view_ocr_raw: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_view_audit_logs: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_manage_intake: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_verify_ocr: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_manage_appointments: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_manage_roster: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_approve_shift_swaps: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_verify_eligibility: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_manage_claims: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_manage_prior_auth: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_view_clinical_notes: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_sign_clinical_notes: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_manage_lab_routing: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_manage_inventory: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_manage_bed_discharge: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_manage_facility_compliance: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_manage_policies: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )
