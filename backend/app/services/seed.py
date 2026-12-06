from datetime import date, datetime, timedelta, timezone
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.rbac import ROLE_DEFINITIONS
from app.core.security import hash_password
from app.models.auth import RolePolicy, User
from app.models.intake import IntakeSession
from app.models.patient import ConsentRecord, InsurancePolicy, MedicalHistory, Patient
from app.services.ehr_sync import sync_patient_to_ehr


DEMO_USERS = [
    {
        "email": "admin@careflow.example.com",
        "full_name": "Dr. Elena Vance (CMIO)",
        "role": "super_admin",
        "department": "Executive Informatics",
    },
    {
        "email": "ops@careflow.example.com",
        "full_name": "Marcus Chen",
        "role": "facility_admin",
        "department": "Hospital Operations",
    },
    {
        "email": "physician@careflow.example.com",
        "full_name": "Dr. Sarah Patel, MD",
        "role": "physician",
        "department": "Internal Medicine",
    },
    {
        "email": "nurse@careflow.example.com",
        "full_name": "Priya Nair, RN",
        "role": "nurse",
        "department": "Triage & Intake",
    },
    {
        "email": "billing@careflow.example.com",
        "full_name": "David Morales",
        "role": "billing_specialist",
        "department": "Revenue Cycle",
    },
    {
        "email": "frontdesk@careflow.example.com",
        "full_name": "Hannah Brooks",
        "role": "front_desk",
        "department": "Patient Access",
    },
    {
        "email": "patient@careflow.example.com",
        "full_name": "Jordan Taylor",
        "role": "patient",
        "department": "Self-Service Portal",
    },
]


def ensure_seed_data(db: Session) -> None:
    """Idempotently seed RBAC policies, demo staff users, and starter intake records."""
    for role_key, definition in ROLE_DEFINITIONS.items():
        existing_policy = db.get(RolePolicy, role_key)
        if not existing_policy:
            db.add(RolePolicy(role=role_key, **definition))

    default_pw_hash = hash_password("Hospital123!")
    for user_def in DEMO_USERS:
        legacy_email = user_def["email"].replace("@careflow.example.com", "@hospital.local")
        existing_user = db.scalar(
            select(User).where(User.email.in_([user_def["email"], legacy_email]))
        )
        if existing_user:
            if existing_user.email != user_def["email"]:
                existing_user.email = user_def["email"]
                db.add(existing_user)
        else:
            db.add(
                User(
                    email=user_def["email"],
                    full_name=user_def["full_name"],
                    role=user_def["role"],
                    department=user_def["department"],
                    password_hash=default_pw_hash,
                    is_active=True,
                )
            )

    db.flush()

    existing_sessions = db.scalar(select(IntakeSession).limit(1))
    if not existing_sessions:
        now = datetime.now(timezone.utc)

        # Sample 1: Completed pre-check-in awaiting front-desk verification
        patient = Patient(
            mrn="MRN-2026-1001",
            first_name="Jordan",
            last_name="Taylor",
            date_of_birth=date(1989, 4, 18),
            gender="female",
            phone="+1-555-0148",
            email="jordan.taylor@example.com",
            preferred_language="English",
            address_line1="420 Oakridge Ave",
            city="Austin",
            state="TX",
            postal_code="78701",
            emergency_contact_name="Alex Taylor",
            emergency_contact_relation="Spouse",
            emergency_contact_phone="+1-555-0199",
            ssn_last4="4821",
            primary_care_physician="Dr. Sarah Patel, MD",
        )
        db.add(patient)
        db.flush()

        db.add(
            MedicalHistory(
                patient_id=patient.id,
                allergies=[{"substance": "Penicillin", "reaction": "Hives", "severity": "severe"}],
                medications=[{"name": "Lisinopril", "dosage": "10 mg", "frequency": "Daily"}],
                chronic_conditions=["Hypertension"],
                surgical_history=[{"procedure": "Appendectomy", "year": "2016"}],
                family_history=["Type 2 Diabetes (Mother)"],
                smoking_status="never",
                alcohol_use="occasional",
                reason_for_visit="Annual wellness exam and blood pressure follow-up",
                pain_level=1,
                notes="Patient prefers morning appointments.",
            )
        )
        db.add(
            InsurancePolicy(
                patient_id=patient.id,
                payer_name="BlueCross BlueShield of Texas",
                member_id="BCB99482710",
                group_number="GRP-77412",
                plan_type="PPO",
                policy_holder_name="Jordan Taylor",
                relationship_to_insured="self",
                rx_bin="003858",
                rx_pcn="A4",
                copay_primary="$25",
                copay_specialist="$50",
                effective_date="2026-01-01",
                verification_status="unverified",
                is_primary=True,
            )
        )
        db.add(
            ConsentRecord(
                patient_id=patient.id,
                consent_type="hipaa_privacy",
                accepted=True,
                signer_name="Jordan Taylor",
                signature_data_url="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==",
                signed_at=now - timedelta(hours=2),
                ip_address="127.0.0.1",
            )
        )
        db.flush()
        db.refresh(patient)
        sync_patient_to_ehr(db, patient)

        db.add(
            IntakeSession(
                id=uuid.uuid4(),
                patient_id=patient.id,
                invite_token="CHK-1001A",
                patient_name_hint="Jordan Taylor",
                patient_phone_hint="+1-555-0148",
                patient_email_hint="jordan.taylor@example.com",
                scheduled_visit_at=now + timedelta(hours=2),
                department="Internal Medicine",
                visit_type="Follow-up Consultation",
                assigned_clinician="Dr. Sarah Patel, MD",
                status="pre_checked_in",
                pre_checkin_submitted_at=now - timedelta(hours=2),
                ehr_synced_at=now - timedelta(hours=2),
                notes="Pre-check-in completed online; awaiting front-desk ID scan.",
            )
        )

        # Sample 2: Invited patient who has not yet submitted pre-check-in
        db.add(
            IntakeSession(
                id=uuid.uuid4(),
                patient_id=None,
                invite_token="CHK-2048B",
                patient_name_hint="Liam O'Connor",
                patient_phone_hint="+1-555-0174",
                patient_email_hint="liam.oconnor@example.com",
                scheduled_visit_at=now + timedelta(hours=4),
                department="Cardiology",
                visit_type="New Patient Evaluation",
                assigned_clinician="Dr. Amir Haddad, MD",
                status="invited",
                notes="SMS pre-check-in link queued.",
            )
        )

    db.commit()
