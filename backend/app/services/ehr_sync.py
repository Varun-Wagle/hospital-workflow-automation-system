from datetime import datetime, timezone
from typing import Any, Dict
import uuid

from sqlalchemy.orm import Session

from app.models.patient import Patient


def build_fhir_r4_bundle(patient: Patient) -> Dict[str, Any]:
    """Map patient demographics, medical history, insurance, and consents into an HL7 FHIR R4 Bundle."""
    entries = []

    patient_resource = {
        "resourceType": "Patient",
        "id": str(patient.id),
        "identifier": [
            {
                "system": "urn:hospital:mrn",
                "value": patient.mrn,
            }
        ],
        "active": True,
        "name": [
            {
                "use": "official",
                "family": patient.last_name,
                "given": [patient.first_name],
            }
        ],
        "telecom": [
            {"system": "phone", "value": patient.phone, "use": "mobile"},
            *([{"system": "email", "value": patient.email}] if patient.email else []),
        ],
        "gender": patient.gender,
        "birthDate": patient.date_of_birth.isoformat(),
        "address": [
            {
                "line": [line for line in [patient.address_line1, patient.address_line2] if line],
                "city": patient.city,
                "state": patient.state,
                "postalCode": patient.postal_code,
            }
        ],
        "communication": [
            {
                "language": {"text": patient.preferred_language},
                "preferred": True,
            }
        ],
    }
    entries.append({"resource": patient_resource})

    for policy in patient.insurance_policies:
        entries.append(
            {
                "resource": {
                    "resourceType": "Coverage",
                    "id": str(policy.id),
                    "status": "active",
                    "type": {"text": policy.plan_type or "Medical Insurance"},
                    "subscriberId": policy.member_id,
                    "beneficiary": {"reference": f"Patient/{patient.id}"},
                    "payor": [{"display": policy.payer_name}],
                    "class": (
                        [{"type": {"text": "group"}, "value": policy.group_number}]
                        if policy.group_number
                        else []
                    ),
                }
            }
        )

    if patient.medical_history:
        for idx, allergy in enumerate(patient.medical_history.allergies or []):
            entries.append(
                {
                    "resource": {
                        "resourceType": "AllergyIntolerance",
                        "id": f"allergy-{patient.id}-{idx}",
                        "clinicalStatus": {"text": "active"},
                        "criticality": allergy.get("severity", "moderate"),
                        "code": {"text": allergy.get("substance", "Unknown")},
                        "patient": {"reference": f"Patient/{patient.id}"},
                    }
                }
            )

    for consent in patient.consent_records:
        entries.append(
            {
                "resource": {
                    "resourceType": "Consent",
                    "id": str(consent.id),
                    "status": "active" if consent.accepted else "rejected",
                    "scope": {"text": consent.consent_type},
                    "patient": {"reference": f"Patient/{patient.id}"},
                    "dateTime": consent.signed_at.isoformat(),
                }
            }
        )

    return {
        "resourceType": "Bundle",
        "id": f"bundle-{uuid.uuid4()}",
        "type": "transaction",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "entry": entries,
    }


def sync_patient_to_ehr(db: Session, patient: Patient) -> Patient:
    """Generate and persist the FHIR R4 payload and mark EHR sync complete."""
    if not patient.ehr_external_id:
        patient.ehr_external_id = f"FHIR-{patient.mrn}"
    patient.ehr_fhir_bundle = build_fhir_r4_bundle(patient)
    patient.ehr_sync_status = "synced"
    db.add(patient)
    return patient
