from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.patient import (
    ConsentSignatureIn,
    InsurancePolicyIn,
    MedicalHistoryIn,
    PatientDemographicsIn,
    PatientOut,
)


class IntakeInviteCreate(BaseModel):
    patient_name_hint: str = Field(min_length=2, max_length=200)
    patient_phone_hint: str = Field(min_length=5, max_length=40)
    patient_email_hint: Optional[str] = None
    scheduled_visit_at: Optional[datetime] = None
    department: str = "Outpatient General Medicine"
    visit_type: str = "New Patient Consultation"
    assigned_clinician: Optional[str] = None


class PreCheckInSubmitRequest(BaseModel):
    invite_token: Optional[str] = None
    department: str = "Outpatient General Medicine"
    visit_type: str = "New Patient Consultation"
    demographics: PatientDemographicsIn
    medical_history: MedicalHistoryIn
    insurance: Optional[InsurancePolicyIn] = None
    consents: List[ConsentSignatureIn] = Field(min_length=1)


class PreCheckInSubmitResponse(BaseModel):
    intake_session_id: UUID
    invite_token: str
    patient_id: UUID
    mrn: str
    status: str
    ehr_sync_status: str
    ehr_external_id: Optional[str] = None
    workflow_event_id: Optional[UUID] = None
    submitted_at: datetime


class OCRScanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    intake_session_id: Optional[UUID] = None
    patient_id: Optional[UUID] = None
    document_type: str
    image_filename: str
    ocr_engine: str
    raw_text: str
    extracted_fields: Dict[str, Any]
    field_confidences: Dict[str, float]
    average_confidence: float
    needs_manual_review: bool
    verification_status: str
    verified_fields: Optional[Dict[str, Any]] = None
    verified_at: Optional[datetime] = None
    created_at: datetime


class OCRVerifyRequest(BaseModel):
    verified_fields: Dict[str, Any]
    apply_to_patient: bool = True
    intake_session_id: Optional[UUID] = None
    patient_id: Optional[UUID] = None


class IntakeStatusUpdateRequest(BaseModel):
    status: str = Field(
        pattern="^(invited|in_progress|pre_checked_in|ocr_pending|verified|checked_in|cancelled)$"
    )
    notes: Optional[str] = None


class IntakeSessionSummary(BaseModel):
    id: UUID
    invite_token: str
    patient_id: Optional[UUID] = None
    mrn: Optional[str] = None
    patient_name: str
    patient_phone: str
    department: str
    visit_type: str
    assigned_clinician: Optional[str] = None
    scheduled_visit_at: Optional[datetime] = None
    status: str
    ehr_sync_status: Optional[str] = None
    ocr_scan_count: int = 0
    consent_count: int = 0
    pre_checkin_submitted_at: Optional[datetime] = None
    checked_in_at: Optional[datetime] = None
    created_at: datetime


class IntakeSessionDetail(BaseModel):
    id: UUID
    invite_token: str
    patient_name_hint: str
    patient_phone_hint: str
    patient_email_hint: Optional[str] = None
    department: str
    visit_type: str
    assigned_clinician: Optional[str] = None
    scheduled_visit_at: Optional[datetime] = None
    status: str
    pre_checkin_submitted_at: Optional[datetime] = None
    checked_in_at: Optional[datetime] = None
    ehr_synced_at: Optional[datetime] = None
    notes: Optional[str] = None
    patient: Optional[PatientOut] = None
    ocr_scans: List[OCRScanOut] = Field(default_factory=list)
    restricted_sections: List[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class WorkflowEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    module: str
    event_type: str
    intake_session_id: Optional[UUID] = None
    patient_id: Optional[UUID] = None
    payload: Dict[str, Any]
    target_url: str
    delivery_status: str
    http_status: Optional[int] = None
    response_body: Optional[str] = None
    created_at: datetime


class N8NCallbackPayload(BaseModel):
    event_type: str
    intake_session_id: Optional[UUID] = None
    patient_id: Optional[UUID] = None
    status: Optional[str] = None
    ehr_external_id: Optional[str] = None
    message: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
