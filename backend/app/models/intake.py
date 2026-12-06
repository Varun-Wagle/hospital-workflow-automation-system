from datetime import datetime
from typing import Any, Dict, List
import uuid

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.auth import utcnow


class IntakeSession(Base):
    __tablename__ = "intake_sessions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("patients.id", ondelete="SET NULL"), nullable=True, index=True
    )
    invite_token: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    patient_name_hint: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    patient_phone_hint: Mapped[str] = mapped_column(String(40), default="", nullable=False)
    patient_email_hint: Mapped[str | None] = mapped_column(String(255), nullable=True)

    scheduled_visit_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    department: Mapped[str] = mapped_column(String(120), default="Outpatient General Medicine", nullable=False)
    visit_type: Mapped[str] = mapped_column(String(80), default="New Patient Consultation", nullable=False)
    assigned_clinician: Mapped[str | None] = mapped_column(String(200), nullable=True)

    status: Mapped[str] = mapped_column(String(40), default="invited", nullable=False, index=True)
    pre_checkin_submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    checked_in_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    verified_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    ehr_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    patient: Mapped["Patient | None"] = relationship(back_populates="intake_sessions")
    ocr_scans: Mapped[List["OCRScanRecord"]] = relationship(
        back_populates="intake_session", cascade="all, delete-orphan"
    )


class OCRScanRecord(Base):
    __tablename__ = "ocr_scan_records"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    intake_session_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("intake_sessions.id", ondelete="CASCADE"), nullable=True, index=True
    )
    patient_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("patients.id", ondelete="SET NULL"), nullable=True, index=True
    )
    document_type: Mapped[str] = mapped_column(String(50), nullable=False)
    image_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    image_path: Mapped[str] = mapped_column(String(500), nullable=False)
    ocr_engine: Mapped[str] = mapped_column(String(60), default="rapidocr-onnxruntime", nullable=False)
    raw_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    extracted_fields: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    field_confidences: Mapped[Dict[str, float]] = mapped_column(JSONB, default=dict, nullable=False)
    average_confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    needs_manual_review: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    verification_status: Mapped[str] = mapped_column(String(40), default="pending_review", nullable=False)
    verified_fields: Mapped[Dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    verified_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    intake_session: Mapped["IntakeSession | None"] = relationship(back_populates="ocr_scans")


class WorkflowEvent(Base):
    __tablename__ = "workflow_events"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    module: Mapped[str] = mapped_column(String(60), default="patient_intake", nullable=False)
    event_type: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    intake_session_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    patient_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    payload: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    target_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    delivery_status: Mapped[str] = mapped_column(String(40), default="dispatched", nullable=False)
    http_status: Mapped[int | None] = mapped_column(Integer, nullable=True)
    response_body: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
