from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=4)


class DemoSwitchRequest(BaseModel):
    role: str


class RolePolicyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    role: str
    display_name: str
    authority_level: int
    description: str
    can_view_demographics: bool
    can_view_medical_history: bool
    can_view_insurance: bool
    can_view_consent_signatures: bool
    can_view_ocr_raw: bool
    can_view_audit_logs: bool
    can_manage_intake: bool
    can_verify_ocr: bool
    can_manage_appointments: bool
    can_manage_roster: bool
    can_approve_shift_swaps: bool
    can_verify_eligibility: bool
    can_manage_claims: bool
    can_manage_prior_auth: bool
    can_view_clinical_notes: bool
    can_sign_clinical_notes: bool
    can_manage_lab_routing: bool
    can_manage_inventory: bool
    can_manage_bed_discharge: bool
    can_manage_facility_compliance: bool
    can_manage_policies: bool
    updated_at: datetime


class RolePolicyUpdate(BaseModel):
    can_view_demographics: Optional[bool] = None
    can_view_medical_history: Optional[bool] = None
    can_view_insurance: Optional[bool] = None
    can_view_consent_signatures: Optional[bool] = None
    can_view_ocr_raw: Optional[bool] = None
    can_view_audit_logs: Optional[bool] = None
    can_manage_intake: Optional[bool] = None
    can_verify_ocr: Optional[bool] = None
    can_manage_appointments: Optional[bool] = None
    can_manage_roster: Optional[bool] = None
    can_approve_shift_swaps: Optional[bool] = None
    can_verify_eligibility: Optional[bool] = None
    can_manage_claims: Optional[bool] = None
    can_manage_prior_auth: Optional[bool] = None
    can_view_clinical_notes: Optional[bool] = None
    can_sign_clinical_notes: Optional[bool] = None
    can_manage_lab_routing: Optional[bool] = None
    can_manage_inventory: Optional[bool] = None
    can_manage_bed_discharge: Optional[bool] = None
    can_manage_facility_compliance: Optional[bool] = None
    can_manage_policies: Optional[bool] = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    full_name: str
    role: str
    department: str
    is_active: bool


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
    policy: RolePolicyOut
