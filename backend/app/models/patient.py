from datetime import date, datetime
from typing import Any, Dict, List
import uuid

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.auth import utcnow


class Patient(Base):
    __tablename__ = "patients"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    mrn: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    first_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    last_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    date_of_birth: Mapped[date] = mapped_column(Date, nullable=False)
    gender: Mapped[str] = mapped_column(String(40), default="prefer_not_to_say", nullable=False)
    phone: Mapped[str] = mapped_column(String(40), nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    preferred_language: Mapped[str] = mapped_column(String(60), default="English", nullable=False)

    address_line1: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    address_line2: Mapped[str | None] = mapped_column(String(255), nullable=True)
    city: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    state: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    postal_code: Mapped[str] = mapped_column(String(30), default="", nullable=False)

    emergency_contact_name: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    emergency_contact_relation: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    emergency_contact_phone: Mapped[str] = mapped_column(String(40), default="", nullable=False)
    ssn_last4: Mapped[str | None] = mapped_column(String(4), nullable=True)
    primary_care_physician: Mapped[str | None] = mapped_column(String(200), nullable=True)

    ehr_sync_status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    ehr_external_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    ehr_fhir_bundle: Mapped[Dict[str, Any] | None] = mapped_column(JSONB, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    medical_history: Mapped["MedicalHistory | None"] = relationship(
        back_populates="patient", uselist=False, cascade="all, delete-orphan"
    )
    insurance_policies: Mapped[List["InsurancePolicy"]] = relationship(
        back_populates="patient", cascade="all, delete-orphan"
    )
    consent_records: Mapped[List["ConsentRecord"]] = relationship(
        back_populates="patient", cascade="all, delete-orphan"
    )
    intake_sessions: Mapped[List["IntakeSession"]] = relationship(
        back_populates="patient", cascade="all, delete-orphan"
    )


class MedicalHistory(Base):
    __tablename__ = "medical_histories"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("patients.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    allergies: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    medications: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    chronic_conditions: Mapped[List[str]] = mapped_column(JSONB, default=list, nullable=False)
    surgical_history: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    family_history: Mapped[List[str]] = mapped_column(JSONB, default=list, nullable=False)
    smoking_status: Mapped[str] = mapped_column(String(60), default="never", nullable=False)
    alcohol_use: Mapped[str] = mapped_column(String(60), default="none", nullable=False)
    reason_for_visit: Mapped[str] = mapped_column(Text, default="", nullable=False)
    pain_level: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    patient: Mapped["Patient"] = relationship(back_populates="medical_history")


class InsurancePolicy(Base):
    __tablename__ = "insurance_policies"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    payer_name: Mapped[str] = mapped_column(String(200), nullable=False)
    member_id: Mapped[str] = mapped_column(String(120), nullable=False)
    group_number: Mapped[str | None] = mapped_column(String(120), nullable=True)
    plan_type: Mapped[str | None] = mapped_column(String(80), nullable=True)
    policy_holder_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    policy_holder_dob: Mapped[str | None] = mapped_column(String(40), nullable=True)
    relationship_to_insured: Mapped[str] = mapped_column(String(60), default="self", nullable=False)
    rx_bin: Mapped[str | None] = mapped_column(String(40), nullable=True)
    rx_pcn: Mapped[str | None] = mapped_column(String(40), nullable=True)
    copay_primary: Mapped[str | None] = mapped_column(String(40), nullable=True)
    copay_specialist: Mapped[str | None] = mapped_column(String(40), nullable=True)
    effective_date: Mapped[str | None] = mapped_column(String(40), nullable=True)
    verification_status: Mapped[str] = mapped_column(String(40), default="unverified", nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    patient: Mapped["Patient"] = relationship(back_populates="insurance_policies")


class ConsentRecord(Base):
    __tablename__ = "consent_records"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    intake_session_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("intake_sessions.id", ondelete="SET NULL"), nullable=True
    )
    consent_type: Mapped[str] = mapped_column(String(80), nullable=False)
    accepted: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    signer_name: Mapped[str] = mapped_column(String(200), nullable=False)
    signature_data_url: Mapped[str] = mapped_column(Text, nullable=False)
    signed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(512), nullable=True)

    patient: Mapped["Patient"] = relationship(back_populates="consent_records")
