from datetime import datetime
from typing import Any, Dict
import uuid

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.auth import utcnow


class ClinicalNote(Base):
    __tablename__ = "clinical_notes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    note_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    patient_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("patients.id", ondelete="SET NULL"), nullable=True, index=True
    )
    appointment_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("appointments.id", ondelete="SET NULL"), nullable=True
    )
    patient_name: Mapped[str] = mapped_column(String(200), nullable=False)
    patient_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    department: Mapped[str] = mapped_column(String(120), default="Internal Medicine", nullable=False)
    encounter_type: Mapped[str] = mapped_column(String(60), default="outpatient_consult", nullable=False)
    clinician_name: Mapped[str] = mapped_column(String(200), default="Dr. Sarah Patel, MD", nullable=False)

    raw_transcript: Mapped[str] = mapped_column(Text, default="", nullable=False)
    vitals: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)

    soap_subjective: Mapped[str] = mapped_column(Text, default="", nullable=False)
    soap_objective: Mapped[str] = mapped_column(Text, default="", nullable=False)
    soap_assessment: Mapped[str] = mapped_column(Text, default="", nullable=False)
    soap_plan: Mapped[str] = mapped_column(Text, default="", nullable=False)
    discharge_summary: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)

    status: Mapped[str] = mapped_column(String(30), default="pending_review", nullable=False, index=True)
    signed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    signed_by_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    signed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class LabResult(Base):
    __tablename__ = "lab_results"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    accession_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    patient_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("patients.id", ondelete="SET NULL"), nullable=True, index=True
    )
    patient_name: Mapped[str] = mapped_column(String(200), nullable=False)
    patient_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    ordering_provider: Mapped[str] = mapped_column(String(200), default="Dr. Sarah Patel, MD", nullable=False)

    test_panel: Mapped[str] = mapped_column(String(120), nullable=False)
    test_name: Mapped[str] = mapped_column(String(120), nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(40), nullable=False)
    reference_low: Mapped[float] = mapped_column(Float, nullable=False)
    reference_high: Mapped[float] = mapped_column(Float, nullable=False)

    severity: Mapped[str] = mapped_column(String(30), nullable=False, index=True)  # normal | abnormal | critical
    routing_destination: Mapped[str] = mapped_column(String(50), nullable=False)  # patient_portal | physician_alert_queue
    plain_language_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)

    portal_released: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    portal_released_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    critical_acknowledged: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    acknowledged_by_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    clinical_action_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
