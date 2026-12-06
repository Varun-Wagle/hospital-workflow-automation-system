from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class EligibilityCheckRequest(BaseModel):
    appointment_id: Optional[UUID] = None
    patient_id: Optional[UUID] = None
    patient_name: Optional[str] = None
    payer_name: Optional[str] = None
    member_id: Optional[str] = None
    service_date: Optional[datetime] = None
    verification_window: str = Field(default="manual_desk", pattern="^(48h_auto|manual_desk)$")


class EligibilityVerificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    patient_id: Optional[UUID] = None
    appointment_id: Optional[UUID] = None
    patient_name: str
    payer_name: str
    member_id: str
    service_date: datetime
    verification_window: str
    coverage_active: bool
    plan_name: str
    copay_primary: float
    copay_specialist: float
    deductible_total: float
    deductible_remaining: float
    out_of_pocket_remaining: float
    coinsurance_pct: int
    status: str
    x12_271_summary: Dict[str, Any]
    checked_at: datetime


class ICD10CodeItem(BaseModel):
    code: str
    description: str
    confidence: float = 0.9


class CPTCodeItem(BaseModel):
    code: str
    description: str
    modifiers: List[str] = Field(default_factory=list)
    units: int = 1
    charge: float = 150.0
    confidence: float = 0.9


class ScrubIssue(BaseModel):
    severity: str  # error | warning
    code: str
    field: str
    message: str
    auto_fix_hint: Optional[str] = None


class CodingSuggestRequest(BaseModel):
    clinical_notes: str = Field(min_length=10)
    visit_type: str = "Outpatient Consultation"
    department: str = "Internal Medicine"


class CodingSuggestResponse(BaseModel):
    icd10_codes: List[ICD10CodeItem]
    cpt_codes: List[CPTCodeItem]
    rationale: str


class ClaimCreateRequest(BaseModel):
    patient_id: Optional[UUID] = None
    appointment_id: Optional[UUID] = None
    patient_name: str = Field(min_length=2)
    payer_name: str = Field(min_length=2)
    member_id: str = Field(min_length=2)
    rendering_provider: str = "Dr. Sarah Patel, MD"
    clinical_notes: str = Field(min_length=5)
    icd10_codes: List[ICD10CodeItem] = Field(default_factory=list)
    cpt_codes: List[CPTCodeItem] = Field(default_factory=list)
    auto_code_from_notes: bool = True


class ClaimUpdateCodesRequest(BaseModel):
    icd10_codes: Optional[List[ICD10CodeItem]] = None
    cpt_codes: Optional[List[CPTCodeItem]] = None
    clinical_notes: Optional[str] = None


class MedicalClaimOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    claim_number: str
    patient_id: Optional[UUID] = None
    appointment_id: Optional[UUID] = None
    patient_name: str
    payer_name: str
    member_id: str
    rendering_provider: str
    clinical_notes: str
    icd10_codes: List[ICD10CodeItem]
    cpt_codes: List[CPTCodeItem]
    total_charge: float
    scrub_score: int
    scrub_issues: List[ScrubIssue]
    status: str
    ai_coding_rationale: str
    submitted_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class PriorAuthCreateRequest(BaseModel):
    patient_id: Optional[UUID] = None
    appointment_id: Optional[UUID] = None
    patient_name: str = Field(min_length=2)
    payer_name: str = Field(min_length=2)
    member_id: str = Field(min_length=2)
    procedure_name: str = Field(min_length=2)
    cpt_code: str = Field(min_length=3, max_length=20)
    icd10_code: str = Field(min_length=3, max_length=20)
    ordering_provider: str = "Dr. Sarah Patel, MD"
    clinical_justification: str = Field(min_length=10)
    portal_name: str = "Availity / Payer Portal"


class PriorAuthOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    auth_reference: str
    patient_id: Optional[UUID] = None
    appointment_id: Optional[UUID] = None
    patient_name: str
    payer_name: str
    member_id: str
    procedure_name: str
    cpt_code: str
    icd10_code: str
    ordering_provider: str
    clinical_justification: str
    portal_name: str
    status: str
    payer_auth_number: Optional[str] = None
    poll_count: int
    last_polled_at: Optional[datetime] = None
    status_history: List[Dict[str, Any]]
    submitted_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
