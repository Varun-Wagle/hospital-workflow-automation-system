from typing import Any, Dict, List


ROLE_DEFINITIONS: Dict[str, Dict[str, Any]] = {
    "patient": {
        "display_name": "Patient (Self-Service)",
        "authority_level": 10,
        "description": "Can complete digital pre-check-in and view own intake receipt.",
        "can_view_demographics": True,
        "can_view_medical_history": True,
        "can_view_insurance": True,
        "can_view_consent_signatures": True,
        "can_view_ocr_raw": False,
        "can_view_audit_logs": False,
        "can_manage_intake": False,
        "can_verify_ocr": False,
        "can_manage_appointments": False,
        "can_manage_roster": False,
        "can_approve_shift_swaps": False,
        "can_verify_eligibility": False,
        "can_manage_claims": False,
        "can_manage_prior_auth": False,
        "can_view_clinical_notes": True,
        "can_sign_clinical_notes": False,
        "can_manage_lab_routing": False,
        "can_manage_inventory": False,
        "can_manage_bed_discharge": False,
        "can_manage_facility_compliance": False,
        "can_manage_policies": False,
    },
    "front_desk": {
        "display_name": "Front Desk Registrar",
        "authority_level": 20,
        "description": "Handles check-in queue, ID/insurance scanning, and demographic verification.",
        "can_view_demographics": True,
        "can_view_medical_history": False,
        "can_view_insurance": True,
        "can_view_consent_signatures": True,
        "can_view_ocr_raw": True,
        "can_view_audit_logs": False,
        "can_manage_intake": True,
        "can_verify_ocr": True,
        "can_manage_appointments": True,
        "can_manage_roster": False,
        "can_approve_shift_swaps": False,
        "can_verify_eligibility": True,
        "can_manage_claims": False,
        "can_manage_prior_auth": False,
        "can_view_clinical_notes": False,
        "can_sign_clinical_notes": False,
        "can_manage_lab_routing": False,
        "can_manage_inventory": False,
        "can_manage_bed_discharge": False,
        "can_manage_facility_compliance": False,
        "can_manage_policies": False,
    },
    "billing_specialist": {
        "display_name": "Billing & Insurance Specialist",
        "authority_level": 30,
        "description": "Verifies coverage, payer details, and financial responsibility agreements.",
        "can_view_demographics": True,
        "can_view_medical_history": False,
        "can_view_insurance": True,
        "can_view_consent_signatures": False,
        "can_view_ocr_raw": True,
        "can_view_audit_logs": False,
        "can_manage_intake": False,
        "can_verify_ocr": True,
        "can_manage_appointments": False,
        "can_manage_roster": False,
        "can_approve_shift_swaps": False,
        "can_verify_eligibility": True,
        "can_manage_claims": True,
        "can_manage_prior_auth": True,
        "can_view_clinical_notes": False,
        "can_sign_clinical_notes": False,
        "can_manage_lab_routing": False,
        "can_manage_inventory": False,
        "can_manage_bed_discharge": False,
        "can_manage_facility_compliance": False,
        "can_manage_policies": False,
    },
    "nurse": {
        "display_name": "Triage / Intake Nurse",
        "authority_level": 40,
        "description": "Reviews patient allergies, medications, conditions, and clinical readiness.",
        "can_view_demographics": True,
        "can_view_medical_history": True,
        "can_view_insurance": False,
        "can_view_consent_signatures": True,
        "can_view_ocr_raw": False,
        "can_view_audit_logs": False,
        "can_manage_intake": True,
        "can_verify_ocr": False,
        "can_manage_appointments": True,
        "can_manage_roster": False,
        "can_approve_shift_swaps": False,
        "can_verify_eligibility": False,
        "can_manage_claims": False,
        "can_manage_prior_auth": True,
        "can_view_clinical_notes": True,
        "can_sign_clinical_notes": False,
        "can_manage_lab_routing": True,
        "can_manage_inventory": True,
        "can_manage_bed_discharge": True,
        "can_manage_facility_compliance": False,
        "can_manage_policies": False,
    },
    "physician": {
        "display_name": "Attending Physician",
        "authority_level": 50,
        "description": "Full clinical view of patient demographics, medical history, and EHR sync.",
        "can_view_demographics": True,
        "can_view_medical_history": True,
        "can_view_insurance": True,
        "can_view_consent_signatures": True,
        "can_view_ocr_raw": True,
        "can_view_audit_logs": True,
        "can_manage_intake": True,
        "can_verify_ocr": True,
        "can_manage_appointments": True,
        "can_manage_roster": False,
        "can_approve_shift_swaps": True,
        "can_verify_eligibility": True,
        "can_manage_claims": False,
        "can_manage_prior_auth": True,
        "can_view_clinical_notes": True,
        "can_sign_clinical_notes": True,
        "can_manage_lab_routing": True,
        "can_manage_inventory": False,
        "can_manage_bed_discharge": True,
        "can_manage_facility_compliance": False,
        "can_manage_policies": False,
    },
    "facility_admin": {
        "display_name": "Facility Operations Admin",
        "authority_level": 80,
        "description": "Oversees intake workflows, n8n automations, and compliance audit trails.",
        "can_view_demographics": True,
        "can_view_medical_history": False,
        "can_view_insurance": True,
        "can_view_consent_signatures": True,
        "can_view_ocr_raw": True,
        "can_view_audit_logs": True,
        "can_manage_intake": True,
        "can_verify_ocr": True,
        "can_manage_appointments": True,
        "can_manage_roster": True,
        "can_approve_shift_swaps": True,
        "can_verify_eligibility": True,
        "can_manage_claims": True,
        "can_manage_prior_auth": True,
        "can_view_clinical_notes": False,
        "can_sign_clinical_notes": False,
        "can_manage_lab_routing": False,
        "can_manage_inventory": True,
        "can_manage_bed_discharge": True,
        "can_manage_facility_compliance": True,
        "can_manage_policies": True,
    },
    "super_admin": {
        "display_name": "Chief Medical Information Officer",
        "authority_level": 100,
        "description": "Unrestricted access across all clinical, operational, and authority policies.",
        "can_view_demographics": True,
        "can_view_medical_history": True,
        "can_view_insurance": True,
        "can_view_consent_signatures": True,
        "can_view_ocr_raw": True,
        "can_view_audit_logs": True,
        "can_manage_intake": True,
        "can_verify_ocr": True,
        "can_manage_appointments": True,
        "can_manage_roster": True,
        "can_approve_shift_swaps": True,
        "can_verify_eligibility": True,
        "can_manage_claims": True,
        "can_manage_prior_auth": True,
        "can_view_clinical_notes": True,
        "can_sign_clinical_notes": True,
        "can_manage_lab_routing": True,
        "can_manage_inventory": True,
        "can_manage_bed_discharge": True,
        "can_manage_facility_compliance": True,
        "can_manage_policies": True,
    },
}


def mask_patient_record(data: Dict[str, Any], policy: Any) -> Dict[str, Any]:
    """Filter or mask patient intake fields according to the caller's role visibility policy."""
    restricted: List[str] = []
    masked = dict(data)

    if not getattr(policy, "can_view_demographics", False):
        restricted.append("demographics")
        masked["date_of_birth"] = None
        masked["phone"] = "[RESTRICTED]"
        masked["email"] = "[RESTRICTED]"
        masked["address_line1"] = "[RESTRICTED]"
        masked["address_line2"] = None
        masked["city"] = None
        masked["state"] = None
        masked["postal_code"] = None
        masked["emergency_contact_name"] = "[RESTRICTED]"
        masked["emergency_contact_phone"] = "[RESTRICTED]"
        masked["ssn_last4"] = None

    if not getattr(policy, "can_view_medical_history", False):
        restricted.append("medical_history")
        masked["medical_history"] = None

    if not getattr(policy, "can_view_insurance", False):
        restricted.append("insurance_policies")
        masked["insurance_policies"] = []

    if not getattr(policy, "can_view_consent_signatures", False):
        restricted.append("consent_records")
        masked["consent_records"] = []

    if not getattr(policy, "can_view_ocr_raw", False):
        restricted.append("ocr_scans")
        masked["ocr_scans"] = []

    if not getattr(policy, "can_view_audit_logs", False):
        restricted.append("ehr_fhir_bundle")
        masked["ehr_fhir_bundle"] = None

    masked["restricted_sections"] = restricted
    return masked
