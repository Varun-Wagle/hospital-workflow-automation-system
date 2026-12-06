from datetime import date, datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AllergyItem(BaseModel):
    substance: str
    reaction: str = ""
    severity: str = "moderate"


class MedicationItem(BaseModel):
    name: str
    dosage: str = ""
    frequency: str = ""


class SurgicalHistoryItem(BaseModel):
    procedure: str
    year: str = ""


class MedicalHistoryIn(BaseModel):
    allergies: List[AllergyItem] = Field(default_factory=list)
    medications: List[MedicationItem] = Field(default_factory=list)
    chronic_conditions: List[str] = Field(default_factory=list)
    surgical_history: List[SurgicalHistoryItem] = Field(default_factory=list)
    family_history: List[str] = Field(default_factory=list)
    smoking_status: str = "never"
    alcohol_use: str = "none"
    reason_for_visit: str = ""
    pain_level: int = Field(default=0, ge=0, le=10)
    notes: Optional[str] = None


class MedicalHistoryOut(MedicalHistoryIn):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    patient_id: UUID
    updated_at: datetime


class InsurancePolicyIn(BaseModel):
    payer_name: str
    member_id: str
    group_number: Optional[str] = None
    plan_type: Optional[str] = None
    policy_holder_name: Optional[str] = None
    policy_holder_dob: Optional[str] = None
    relationship_to_insured: str = "self"
    rx_bin: Optional[str] = None
    rx_pcn: Optional[str] = None
    copay_primary: Optional[str] = None
    copay_specialist: Optional[str] = None
    effective_date: Optional[str] = None
    is_primary: bool = True


class InsurancePolicyOut(InsurancePolicyIn):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    patient_id: UUID
    verification_status: str
    created_at: datetime
    updated_at: datetime


class ConsentSignatureIn(BaseModel):
    consent_type: str = Field(pattern="^(hipaa_privacy|treatment_consent|financial_responsibility)$")
    accepted: bool = True
    signer_name: str = Field(min_length=2)
    signature_data_url: str = Field(min_length=20)


class ConsentRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    patient_id: UUID
    intake_session_id: Optional[UUID] = None
    consent_type: str
    accepted: bool
    signer_name: str
    signature_data_url: str
    signed_at: datetime
    ip_address: Optional[str] = None


class PatientDemographicsIn(BaseModel):
    first_name: str = Field(min_length=1, max_length=120)
    last_name: str = Field(min_length=1, max_length=120)
    date_of_birth: date
    gender: str = "prefer_not_to_say"
    phone: str = Field(min_length=5, max_length=40)
    email: Optional[str] = None
    preferred_language: str = "English"
    address_line1: str = ""
    address_line2: Optional[str] = None
    city: str = ""
    state: str = ""
    postal_code: str = ""
    emergency_contact_name: str = ""
    emergency_contact_relation: str = ""
    emergency_contact_phone: str = ""
    ssn_last4: Optional[str] = Field(default=None, max_length=4)
    primary_care_physician: Optional[str] = None


class PatientOut(BaseModel):
    id: UUID
    mrn: str
    first_name: str
    last_name: str
    date_of_birth: Optional[date] = None
    gender: str
    phone: str
    email: Optional[str] = None
    preferred_language: str
    address_line1: str
    address_line2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    postal_code: Optional[str] = None
    emergency_contact_name: str
    emergency_contact_relation: str
    emergency_contact_phone: str
    ssn_last4: Optional[str] = None
    primary_care_physician: Optional[str] = None
    ehr_sync_status: str
    ehr_external_id: Optional[str] = None
    ehr_fhir_bundle: Optional[Dict[str, Any]] = None
    medical_history: Optional[MedicalHistoryOut] = None
    insurance_policies: List[InsurancePolicyOut] = Field(default_factory=list)
    consent_records: List[ConsentRecordOut] = Field(default_factory=list)
    restricted_sections: List[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
