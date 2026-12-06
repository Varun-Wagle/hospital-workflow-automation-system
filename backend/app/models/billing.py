from datetime import datetime
from typing import Any, Dict, List
import uuid

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.auth import utcnow


class EligibilityVerification(Base):
    __tablename__ = "eligibility_verifications"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("patients.id", ondelete="SET NULL"), nullable=True, index=True
    )
    appointment_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("appointments.id", ondelete="SET NULL"), nullable=True, index=True
    )
    insurance_policy_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("insurance_policies.id", ondelete="SET NULL"), nullable=True
    )
    patient_name: Mapped[str] = mapped_column(String(200), nullable=False)
    payer_name: Mapped[str] = mapped_column(String(200), nullable=False)
    member_id: Mapped[str] = mapped_column(String(120), nullable=False)
    service_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    verification_window: Mapped[str] = mapped_column(String(40), default="48h_auto", nullable=False)
    coverage_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    plan_name: Mapped[str] = mapped_column(String(160), default="PPO Gold", nullable=False)
    copay_primary: Mapped[float] = mapped_column(Float, default=25.0, nullable=False)
    copay_specialist: Mapped[float] = mapped_column(Float, default=50.0, nullable=False)
    deductible_total: Mapped[float] = mapped_column(Float, default=1500.0, nullable=False)
    deductible_remaining: Mapped[float] = mapped_column(Float, default=450.0, nullable=False)
    out_of_pocket_remaining: Mapped[float] = mapped_column(Float, default=2100.0, nullable=False)
    coinsurance_pct: Mapped[int] = mapped_column(Integer, default=20, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="verified_active", nullable=False, index=True)
    x12_271_summary: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class MedicalClaim(Base):
    __tablename__ = "medical_claims"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    claim_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    patient_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("patients.id", ondelete="SET NULL"), nullable=True, index=True
    )
    appointment_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("appointments.id", ondelete="SET NULL"), nullable=True
    )
    patient_name: Mapped[str] = mapped_column(String(200), nullable=False)
    payer_name: Mapped[str] = mapped_column(String(200), nullable=False)
    member_id: Mapped[str] = mapped_column(String(120), nullable=False)
    rendering_provider: Mapped[str] = mapped_column(String(200), nullable=False)
    clinical_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)

    icd10_codes: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    cpt_codes: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    total_charge: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    scrub_score: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    scrub_issues: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="draft", nullable=False, index=True)
    ai_coding_rationale: Mapped[str] = mapped_column(Text, default="", nullable=False)

    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class PriorAuthorization(Base):
    __tablename__ = "prior_authorizations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    auth_reference: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    patient_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("patients.id", ondelete="SET NULL"), nullable=True, index=True
    )
    appointment_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("appointments.id", ondelete="SET NULL"), nullable=True
    )
    patient_name: Mapped[str] = mapped_column(String(200), nullable=False)
    payer_name: Mapped[str] = mapped_column(String(200), nullable=False)
    member_id: Mapped[str] = mapped_column(String(120), nullable=False)
    procedure_name: Mapped[str] = mapped_column(String(200), nullable=False)
    cpt_code: Mapped[str] = mapped_column(String(20), nullable=False)
    icd10_code: Mapped[str] = mapped_column(String(20), nullable=False)
    ordering_provider: Mapped[str] = mapped_column(String(200), nullable=False)
    clinical_justification: Mapped[str] = mapped_column(Text, default="", nullable=False)
    portal_name: Mapped[str] = mapped_column(String(120), default="Availity / Payer Portal", nullable=False)

    status: Mapped[str] = mapped_column(String(40), default="submitted", nullable=False, index=True)
    payer_auth_number: Mapped[str | None] = mapped_column(String(80), nullable=True)
    poll_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_polled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status_history: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)

    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )
