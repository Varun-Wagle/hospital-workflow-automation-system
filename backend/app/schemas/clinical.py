from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AmbientScribeRequest(BaseModel):
    patient_id: Optional[UUID] = None
    appointment_id: Optional[UUID] = None
    patient_name: str = Field(min_length=2)
    patient_email: Optional[str] = None
    department: str = "Internal Medicine"
    encounter_type: str = Field(
        default="outpatient_consult", pattern="^(outpatient_consult|urgent_triage|discharge)$"
    )
    clinician_name: str = "Dr. Sarah Patel, MD"
    transcript: str = Field(min_length=15)


class ClinicalNoteUpdateRequest(BaseModel):
    soap_subjective: Optional[str] = None
    soap_objective: Optional[str] = None
    soap_assessment: Optional[str] = None
    soap_plan: Optional[str] = None
    discharge_summary: Optional[Dict[str, Any]] = None


class ClinicalNoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    note_number: str
    patient_id: Optional[UUID] = None
    appointment_id: Optional[UUID] = None
    patient_name: str
    patient_email: Optional[str] = None
    department: str
    encounter_type: str
    clinician_name: str
    raw_transcript: str
    vitals: Dict[str, Any]
    soap_subjective: str
    soap_objective: str
    soap_assessment: str
    soap_plan: str
    discharge_summary: Dict[str, Any]
    status: str
    signed_by_name: Optional[str] = None
    signed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class LabResultIngestRequest(BaseModel):
    patient_id: Optional[UUID] = None
    patient_name: str = Field(min_length=2)
    patient_email: Optional[str] = None
    ordering_provider: str = "Dr. Sarah Patel, MD"
    test_panel: str = "Basic Metabolic Panel"
    test_name: str = Field(min_length=2)
    value: float
    unit: str = "mmol/L"
    reference_low: Optional[float] = None
    reference_high: Optional[float] = None


class LabAcknowledgeRequest(BaseModel):
    clinical_action_note: str = Field(min_length=5)
    release_to_portal: bool = False


class LabResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    accession_number: str
    patient_id: Optional[UUID] = None
    patient_name: str
    patient_email: Optional[str] = None
    ordering_provider: str
    test_panel: str
    test_name: str
    value: float
    unit: str
    reference_low: float
    reference_high: float
    severity: str
    routing_destination: str
    plain_language_summary: str
    portal_released: bool
    portal_released_at: Optional[datetime] = None
    critical_acknowledged: bool
    acknowledged_by_name: Optional[str] = None
    acknowledged_at: Optional[datetime] = None
    clinical_action_note: Optional[str] = None
    collected_at: datetime
    created_at: datetime
