from datetime import date, datetime, timedelta, timezone
import uuid

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.rbac import ROLE_DEFINITIONS
from app.core.security import hash_password
from app.models.auth import RolePolicy, User
from app.models.billing import EligibilityVerification, MedicalClaim, PriorAuthorization
from app.models.clinical import ClinicalNote, LabResult
from app.models.intake import IntakeSession
from app.models.operations import (
    HospitalBed,
    InventoryItem,
)
from app.models.patient import ConsentRecord, InsurancePolicy, MedicalHistory, Patient
from app.models.scheduling import (
    Appointment,
    ReminderMessageLog,
    StaffMember,
    VolumeForecast,
    WaitlistEntry,
)
from app.services.billing_engine import scrub_medical_claim, verify_insurance_eligibility
from app.services.clinical_engine import evaluate_and_route_lab, synthesize_soap_and_discharge
from app.services.ehr_sync import sync_patient_to_ehr
from app.services.operations_engine import log_utility_compliance
from app.services.scheduling_engine import generate_dynamic_roster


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


def _ensure_role_policy_columns(db: Session) -> None:
    """Safely add Module 2 RBAC columns when upgrading an existing Module 1 database."""
    cols = db.execute(
        text(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_name = 'role_policies'"
        )
    ).scalars().all()
    missing = {
        "can_manage_appointments",
        "can_manage_roster",
        "can_approve_shift_swaps",
        "can_verify_eligibility",
        "can_manage_claims",
        "can_manage_prior_auth",
        "can_view_clinical_notes",
        "can_sign_clinical_notes",
        "can_manage_lab_routing",
        "can_manage_inventory",
        "can_manage_bed_discharge",
        "can_manage_facility_compliance",
    } - set(cols)
    if missing:
        for col in missing:
            db.execute(
                text(f"ALTER TABLE role_policies ADD COLUMN IF NOT EXISTS {col} BOOLEAN NOT NULL DEFAULT FALSE")
            )
        db.commit()
        for role_key, definition in ROLE_DEFINITIONS.items():
            policy = db.get(RolePolicy, role_key)
            if policy:
                for col in missing:
                    setattr(policy, col, definition[col])
                db.add(policy)
        db.commit()


def ensure_seed_data(db: Session) -> None:
    """Idempotently seed RBAC policies, demo staff users, and starter intake & scheduling records."""
    _ensure_role_policy_columns(db)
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

    # Seed Module 2: Staff, Forecasts, Appointments, Waitlist, and Initial Roster
    existing_staff = db.scalar(select(StaffMember).limit(1))
    if not existing_staff:
        now = datetime.now(timezone.utc)
        today = now.date()

        staff_seed = [
            StaffMember(
                full_name="Dr. Sarah Patel, MD",
                staff_role="physician",
                department="Internal Medicine",
                certifications=["BLS", "ACLS", "Internal Medicine Board"],
                max_weekly_hours=40,
                hourly_rate=145.0,
            ),
            StaffMember(
                full_name="Dr. Amir Haddad, MD",
                staff_role="physician",
                department="Cardiology",
                certifications=["BLS", "ACLS", "Cardiology"],
                max_weekly_hours=40,
                hourly_rate=165.0,
            ),
            StaffMember(
                full_name="Dr. Marcus Rivera, MD",
                staff_role="physician",
                department="Emergency & Urgent Care",
                certifications=["BLS", "ACLS", "ATLS", "ICU"],
                max_weekly_hours=48,
                hourly_rate=155.0,
            ),
            StaffMember(
                full_name="Dr. Hannah Kim, MD",
                staff_role="physician",
                department="Emergency & Urgent Care",
                certifications=["BLS", "ACLS", "ATLS", "ICU"],
                max_weekly_hours=40,
                hourly_rate=150.0,
            ),
            StaffMember(
                full_name="Priya Nair, RN",
                staff_role="nurse",
                department="Emergency & Urgent Care",
                certifications=["BLS", "ACLS", "CEN"],
                max_weekly_hours=36,
                hourly_rate=58.0,
            ),
            StaffMember(
                full_name="Carlos Mendez, RN",
                staff_role="nurse",
                department="Emergency & Urgent Care",
                certifications=["BLS", "ACLS", "ICU"],
                max_weekly_hours=40,
                hourly_rate=60.0,
            ),
            StaffMember(
                full_name="Sophia Jenkins, RN",
                staff_role="nurse",
                department="Emergency & Urgent Care",
                certifications=["BLS", "ACLS", "PALS"],
                max_weekly_hours=36,
                hourly_rate=57.0,
            ),
            StaffMember(
                full_name="Elena Rostova, RN",
                staff_role="nurse",
                department="Internal Medicine",
                certifications=["BLS", "RN-BC"],
                max_weekly_hours=40,
                hourly_rate=55.0,
            ),
        ]
        db.add_all(staff_seed)
        db.flush()

        # Forecast for Emergency & Urgent Care
        for offset in range(3):
            f_date = today + timedelta(days=offset)
            db.add(
                VolumeForecast(
                    department="Emergency & Urgent Care",
                    forecast_date=f_date,
                    shift_window="morning",
                    predicted_patients=22,
                    required_physicians=1,
                    required_nurses=2,
                    required_certifications=["BLS", "ACLS"],
                )
            )
            db.add(
                VolumeForecast(
                    department="Emergency & Urgent Care",
                    forecast_date=f_date,
                    shift_window="afternoon",
                    predicted_patients=16,
                    required_physicians=1,
                    required_nurses=1,
                    required_certifications=["BLS", "ACLS"],
                )
            )

        # Starter Appointments & Waitlist
        appt1_start = (now + timedelta(days=1)).replace(hour=9, minute=30, second=0, microsecond=0)
        appt1 = Appointment(
            patient_name="Jordan Taylor",
            patient_phone="+1-555-0148",
            patient_email="jordan.taylor@example.com",
            department="Internal Medicine",
            clinician_id=staff_seed[0].id,
            clinician_name="Dr. Sarah Patel, MD",
            visit_type="Follow-up Consultation",
            scheduled_start=appt1_start,
            scheduled_end=appt1_start + timedelta(minutes=30),
            status="reminded",
            reminder_channel="whatsapp",
            reminder_sent_at=now - timedelta(minutes=45),
            confirmation_code="APT-9012A",
            notes="24h automated reminder sent via WhatsApp.",
        )
        appt2_start = (now + timedelta(days=1)).replace(hour=11, minute=0, second=0, microsecond=0)
        appt2 = Appointment(
            patient_name="Liam O'Connor",
            patient_phone="+1-555-0174",
            patient_email="liam.oconnor@example.com",
            department="Cardiology",
            clinician_id=staff_seed[1].id,
            clinician_name="Dr. Amir Haddad, MD",
            visit_type="Echocardiogram Review",
            scheduled_start=appt2_start,
            scheduled_end=appt2_start + timedelta(minutes=45),
            status="scheduled",
            reminder_channel="sms",
            confirmation_code="APT-7741C",
        )
        db.add_all([appt1, appt2])
        db.flush()

        db.add(
            ReminderMessageLog(
                appointment_id=appt1.id,
                direction="outbound",
                channel="whatsapp",
                sender_or_recipient=appt1.patient_phone,
                message_body=(
                    f"[CareFlow Reminder] Hi {appt1.patient_name}, your Internal Medicine visit "
                    f"with Dr. Sarah Patel, MD is tomorrow at 09:30 AM (Ref APT-9012A). "
                    f"Reply CONFIRM, CANCEL, or RESCHEDULE."
                ),
            )
        )

        db.add_all(
            [
                WaitlistEntry(
                    patient_name="Maya Lin",
                    patient_phone="+1-555-0192",
                    patient_email="maya.lin@example.com",
                    department="Internal Medicine",
                    preferred_clinician="Dr. Sarah Patel",
                    preferred_window="morning",
                    urgency_score=9,
                    status="waiting",
                ),
                WaitlistEntry(
                    patient_name="Noah Sterling",
                    patient_phone="+1-555-0165",
                    patient_email="noah.sterling@example.com",
                    department="Cardiology",
                    preferred_window="any",
                    urgency_score=8,
                    status="waiting",
                ),
            ]
        )
        db.flush()
        generate_dynamic_roster(db, "Emergency & Urgent Care", today, days=2)

    # Seed Module 3: Eligibility, Claim with Scrubber Demo, and Prior Authorization
    existing_claim = db.scalar(select(MedicalClaim).limit(1))
    if not existing_claim:
        now = datetime.now(timezone.utc)
        jordan = db.scalar(select(Patient).where(Patient.mrn == "MRN-2026-1001"))
        jordan_appt = db.scalar(
            select(Appointment).where(Appointment.confirmation_code == "APT-9012A")
        )
        verify_insurance_eligibility(
            db,
            patient_id=jordan.id if jordan else None,
            appointment_id=jordan_appt.id if jordan_appt else None,
            patient_name="Jordan Taylor",
            payer_name="BlueCross BlueShield of Texas",
            member_id="BCB99482710",
            service_date=jordan_appt.scheduled_start if jordan_appt else now + timedelta(hours=24),
            verification_window="48h_auto",
        )

        # Starter claim demonstrating missing Modifier -25 caught by scrubber
        demo_claim = MedicalClaim(
            claim_number="CLM-2026-1042",
            patient_id=jordan.id if jordan else None,
            appointment_id=jordan_appt.id if jordan_appt else None,
            patient_name="Jordan Taylor",
            payer_name="BlueCross BlueShield of Texas",
            member_id="BCB99482710",
            rendering_provider="Dr. Sarah Patel, MD",
            clinical_notes=(
                "Follow-up for essential hypertension on Lisinopril 10 mg daily; "
                "new intermittent chest tightness evaluated with routine 12-lead ECG."
            ),
            icd10_codes=[
                {"code": "I10", "description": "Essential (primary) hypertension", "confidence": 0.96},
                {"code": "R07.9", "description": "Chest pain, unspecified", "confidence": 0.93},
            ],
            cpt_codes=[
                {
                    "code": "99214",
                    "description": "Office/outpatient visit, moderate medical decision making",
                    "modifiers": [],
                    "units": 1,
                    "charge": 165.0,
                    "confidence": 0.94,
                },
                {
                    "code": "93000",
                    "description": "Electrocardiogram, routine ECG with interpretation",
                    "modifiers": [],
                    "units": 1,
                    "charge": 85.0,
                    "confidence": 0.95,
                },
            ],
            ai_coding_rationale="Auto-extracted I10 + R07.9 and E/M 99214 + ECG 93000 from clinical notes.",
        )
        db.add(demo_claim)
        db.flush()
        scrub_medical_claim(db, demo_claim)

        db.add(
            PriorAuthorization(
                auth_reference="PA-2026-3088",
                patient_name="Liam O'Connor",
                payer_name="Aetna PPO Commercial",
                member_id="AET4482019",
                procedure_name="Transthoracic Echocardiogram Complete",
                cpt_code="93306",
                icd10_code="I49.9",
                ordering_provider="Dr. Amir Haddad, MD",
                clinical_justification=(
                    "Patient presents with recurrent palpitations and exertional dyspnea; "
                    "baseline transthoracic echocardiogram ordered to evaluate LV function."
                ),
                portal_name="Availity / Aetna Portal",
                status="submitted",
                poll_count=0,
                submitted_at=now - timedelta(hours=1),
                status_history=[
                    {
                        "timestamp": (now - timedelta(hours=1)).isoformat(),
                        "status": "submitted",
                        "note": "Electronic 278 request submitted to Availity / Aetna Portal.",
                    }
                ],
            )
        )

    # Seed Module 4: Ambient SOAP Note & Critical/Normal Lab Routing
    existing_note = db.scalar(select(ClinicalNote).limit(1))
    if not existing_note:
        now = datetime.now(timezone.utc)
        jordan = db.scalar(select(Patient).where(Patient.mrn == "MRN-2026-1001"))
        transcript = (
            "Patient Jordan Taylor presents for blood pressure follow-up and mild intermittent chest tightness over two days. "
            "Vitals show BP 138/86, heart rate 84, temperature 98.4, SpO2 99%. "
            "Physical exam reveals regular cardiac rhythm without murmur and clear lungs bilaterally. "
            "Assessment is stable essential hypertension with atypical chest pain, rule out myocardial strain. "
            "Plan is to continue Lisinopril 10 mg daily, order cardiac Troponin I and Basic Metabolic Panel, and follow up in 2 weeks."
        )
        soap = synthesize_soap_and_discharge(
            transcript=transcript,
            patient_name="Jordan Taylor",
            encounter_type="outpatient_consult",
            department="Internal Medicine",
        )
        db.add(
            ClinicalNote(
                note_number="SOAP-2026-4011",
                patient_id=jordan.id if jordan else None,
                patient_name="Jordan Taylor",
                patient_email="jordan.taylor@example.com",
                department="Internal Medicine",
                encounter_type="outpatient_consult",
                clinician_name="Dr. Sarah Patel, MD",
                raw_transcript=transcript,
                vitals=soap["vitals"],
                soap_subjective=soap["soap_subjective"],
                soap_objective=soap["soap_objective"],
                soap_assessment=soap["soap_assessment"],
                soap_plan=soap["soap_plan"],
                discharge_summary=soap["discharge_summary"],
                status="pending_review",
            )
        )

        # Normal Potassium -> auto-routed to patient portal with plain-language summary
        sev_k, low_k, high_k, panel_k, route_k, sum_k, rel_k = evaluate_and_route_lab("Potassium", 4.2, "mmol/L")
        db.add(
            LabResult(
                accession_number="LAB-2026-9001",
                patient_id=jordan.id if jordan else None,
                patient_name="Jordan Taylor",
                patient_email="jordan.taylor@example.com",
                ordering_provider="Dr. Sarah Patel, MD",
                test_panel=panel_k,
                test_name="Potassium",
                value=4.2,
                unit="mmol/L",
                reference_low=low_k,
                reference_high=high_k,
                severity=sev_k,
                routing_destination=route_k,
                plain_language_summary=sum_k,
                portal_released=rel_k,
                portal_released_at=now - timedelta(minutes=30),
                collected_at=now - timedelta(hours=1),
            )
        )

        # Critical Troponin I -> flagged for immediate physician alert (held from portal)
        sev_t, low_t, high_t, panel_t, route_t, sum_t, rel_t = evaluate_and_route_lab("Troponin I", 0.42, "ng/mL")
        db.add(
            LabResult(
                accession_number="LAB-2026-9002",
                patient_name="Liam O'Connor",
                patient_email="liam.oconnor@example.com",
                ordering_provider="Dr. Amir Haddad, MD",
                test_panel=panel_t,
                test_name="Troponin I",
                value=0.42,
                unit="ng/mL",
                reference_low=low_t,
                reference_high=high_t,
                severity=sev_t,
                routing_destination=route_t,
                plain_language_summary=sum_t,
                portal_released=rel_t,
                critical_acknowledged=False,
                collected_at=now - timedelta(minutes=15),
            )
        )

    # Seed Module 5: Supply Chain Inventory, Hospital Beds & Utility Compliance
    existing_inv = db.scalar(select(InventoryItem).limit(1))
    if not existing_inv:
        now = datetime.now(timezone.utc)
        db.add_all(
            [
                InventoryItem(
                    sku="SKU-GLV-M",
                    barcode_rfid="RFID-8801-GLV",
                    name="Nitrile Exam Gloves (Medium, 100/box)",
                    category="ppe",
                    location="Central Supply & ER",
                    unit="box",
                    quantity_on_hand=26,
                    par_level=20,
                    target_max_level=80,
                    unit_cost=14.5,
                    preferred_vendor="MedLine Direct",
                    last_scanned_at=now - timedelta(hours=3),
                ),
                InventoryItem(
                    sku="SKU-IV-NS1L",
                    barcode_rfid="RFID-8802-IVB",
                    name="0.9% Sodium Chloride IV Bag 1000mL",
                    category="iv_therapy",
                    location="Pharmacy & ICU",
                    unit="bag",
                    quantity_on_hand=45,
                    par_level=30,
                    target_max_level=120,
                    unit_cost=4.25,
                    preferred_vendor="Baxter Healthcare",
                    last_scanned_at=now - timedelta(hours=2),
                ),
                InventoryItem(
                    sku="SKU-SYR-3ML",
                    barcode_rfid="RFID-8803-SYR",
                    name="Sterile 3mL Luer-Lock Syringes (100/box)",
                    category="consumables",
                    location="Outpatient Clinic Supply",
                    unit="box",
                    quantity_on_hand=18,
                    par_level=15,
                    target_max_level=60,
                    unit_cost=19.0,
                    preferred_vendor="BD Medical Supply",
                    last_scanned_at=now - timedelta(hours=4),
                ),
                InventoryItem(
                    sku="SKU-VAC-INS",
                    barcode_rfid="RFID-8804-PHM",
                    name="Insulin Glargine 100U/mL Vials",
                    category="pharmacy",
                    location="Cold-Chain Pharmacy Vault",
                    unit="vial",
                    quantity_on_hand=14,
                    par_level=10,
                    target_max_level=40,
                    unit_cost=68.0,
                    preferred_vendor="McKesson Pharma",
                    last_scanned_at=now - timedelta(hours=1),
                ),
            ]
        )

        db.add_all(
            [
                HospitalBed(
                    bed_code="ICU-101",
                    ward="Intensive Care Unit",
                    bed_type="ICU",
                    status="occupied",
                    current_patient_name="Liam O'Connor",
                    current_patient_mrn="MRN-2026-1044",
                    admitted_at=now - timedelta(days=2),
                ),
                HospitalBed(
                    bed_code="ICU-102",
                    ward="Intensive Care Unit",
                    bed_type="ICU",
                    status="available",
                ),
                HospitalBed(
                    bed_code="MED-201",
                    ward="Medical-Surgical East",
                    bed_type="Med-Surg",
                    status="occupied",
                    current_patient_name="Jordan Taylor",
                    current_patient_mrn="MRN-2026-1001",
                    admitted_at=now - timedelta(days=1),
                ),
                HospitalBed(
                    bed_code="MED-202",
                    ward="Medical-Surgical East",
                    bed_type="Med-Surg",
                    status="available",
                ),
                HospitalBed(
                    bed_code="ER-04",
                    ward="Emergency Department",
                    bed_type="Emergency",
                    status="occupied",
                    current_patient_name="Aria Montgomery",
                    current_patient_mrn="MRN-2026-1088",
                    admitted_at=now - timedelta(hours=5),
                ),
            ]
        )

        log_utility_compliance(
            db,
            category="vaccine_cold_chain",
            sensor_id="TEMP-FRIDGE-A1",
            location="Main Pharmacy Cold-Chain Vault",
            parameter_name="Vaccine Refrigerator Temperature",
            measured_value=4.1,
            unit="°C",
            recorded_by_mode="automated_sensor",
        )
        log_utility_compliance(
            db,
            category="medical_gas",
            sensor_id="GAS-O2-MANIFOLD",
            location="Central Oxygen Bulk Manifold",
            parameter_name="Medical Oxygen Line Pressure",
            measured_value=52.4,
            unit="PSI",
            recorded_by_mode="automated_sensor",
        )
        log_utility_compliance(
            db,
            category="wastewater_effluent",
            sensor_id="EFF-PH-OUTLET",
            location="Facility Effluent Neutralization Tank",
            parameter_name="Wastewater Effluent pH",
            measured_value=7.2,
            unit="pH",
            recorded_by_mode="automated_sensor",
        )

    db.commit()
