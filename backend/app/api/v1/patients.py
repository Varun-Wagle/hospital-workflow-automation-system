from typing import Any, Dict, List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import AuthContext, get_current_auth
from app.core.database import get_db
from app.core.rbac import mask_patient_record
from app.models.patient import Patient
from app.schemas.patient import (
    ConsentRecordOut,
    InsurancePolicyOut,
    MedicalHistoryOut,
    PatientOut,
)


router = APIRouter(prefix="/patients", tags=["Patients & EHR Records"])


def serialize_patient_for_role(patient: Patient, auth: AuthContext) -> PatientOut:
    raw: Dict[str, Any] = {
        "id": patient.id,
        "mrn": patient.mrn,
        "first_name": patient.first_name,
        "last_name": patient.last_name,
        "date_of_birth": patient.date_of_birth,
        "gender": patient.gender,
        "phone": patient.phone,
        "email": patient.email,
        "preferred_language": patient.preferred_language,
        "address_line1": patient.address_line1,
        "address_line2": patient.address_line2,
        "city": patient.city,
        "state": patient.state,
        "postal_code": patient.postal_code,
        "emergency_contact_name": patient.emergency_contact_name,
        "emergency_contact_relation": patient.emergency_contact_relation,
        "emergency_contact_phone": patient.emergency_contact_phone,
        "ssn_last4": patient.ssn_last4,
        "primary_care_physician": patient.primary_care_physician,
        "ehr_sync_status": patient.ehr_sync_status,
        "ehr_external_id": patient.ehr_external_id,
        "ehr_fhir_bundle": patient.ehr_fhir_bundle,
        "medical_history": (
            MedicalHistoryOut.model_validate(patient.medical_history)
            if patient.medical_history
            else None
        ),
        "insurance_policies": [
            InsurancePolicyOut.model_validate(p) for p in patient.insurance_policies
        ],
        "consent_records": [
            ConsentRecordOut.model_validate(c) for c in patient.consent_records
        ],
        "created_at": patient.created_at,
        "updated_at": patient.updated_at,
    }
    masked = mask_patient_record(raw, auth.policy)
    return PatientOut(**masked)


@router.get("", response_model=List[PatientOut])
def list_patients(
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(get_current_auth),
):
    if auth.user.role == "patient":
        stmt = (
            select(Patient)
            .where(Patient.email == auth.user.email)
            .options(
                selectinload(Patient.medical_history),
                selectinload(Patient.insurance_policies),
                selectinload(Patient.consent_records),
            )
        )
    else:
        stmt = (
            select(Patient)
            .options(
                selectinload(Patient.medical_history),
                selectinload(Patient.insurance_policies),
                selectinload(Patient.consent_records),
            )
            .order_by(Patient.updated_at.desc())
        )
    patients = db.scalars(stmt).all()
    return [serialize_patient_for_role(p, auth) for p in patients]


@router.get("/{patient_id}", response_model=PatientOut)
def get_patient(
    patient_id: UUID,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(get_current_auth),
):
    stmt = (
        select(Patient)
        .where(Patient.id == patient_id)
        .options(
            selectinload(Patient.medical_history),
            selectinload(Patient.insurance_policies),
            selectinload(Patient.consent_records),
        )
    )
    patient = db.scalar(stmt)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    return serialize_patient_for_role(patient, auth)
