from datetime import date, datetime, timezone
from pathlib import Path
import secrets
from typing import Any, Dict, List
from uuid import UUID
import uuid

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    Header,
    HTTPException,
    Request,
    Response,
    UploadFile,
    status,
)
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import AuthContext, get_current_auth, require_permission
from app.api.v1.patients import serialize_patient_for_role
from app.core.config import settings
from app.core.database import get_db
from app.models.intake import IntakeSession, OCRScanRecord, WorkflowEvent
from app.models.patient import ConsentRecord, InsurancePolicy, MedicalHistory, Patient
from app.schemas.intake import (
    IntakeInviteCreate,
    IntakeSessionDetail,
    IntakeSessionSummary,
    IntakeStatusUpdateRequest,
    N8NCallbackPayload,
    OCRScanOut,
    OCRVerifyRequest,
    PreCheckInSubmitRequest,
    PreCheckInSubmitResponse,
    WorkflowEventOut,
)
from app.services.ehr_sync import sync_patient_to_ehr
from app.services.n8n_client import dispatch_n8n_event
from app.services.ocr_service import generate_sample_card_png, run_document_ocr


router = APIRouter(prefix="/intake", tags=["Module 1: Patient Intake & Registration"])


def _generate_invite_token() -> str:
    return f"CHK-{secrets.token_hex(3).upper()}"


def _generate_mrn(db: Session) -> str:
    year = datetime.now(timezone.utc).year
    suffix = secrets.token_hex(3).upper()
    candidate = f"MRN-{year}-{suffix}"
    while db.scalar(select(Patient).where(Patient.mrn == candidate)):
        candidate = f"MRN-{year}-{secrets.token_hex(3).upper()}"
    return candidate


def _parse_date_flexible(val: str | None) -> date | None:
    if not val:
        return None
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%m-%d-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(val.strip(), fmt).date()
        except ValueError:
            continue
    return None


@router.post("/invites", response_model=IntakeSessionSummary, status_code=status.HTTP_201_CREATED)
def create_intake_invite(
    payload: IntakeInviteCreate,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_permission("can_manage_intake")),
):
    session = IntakeSession(
        invite_token=_generate_invite_token(),
        patient_name_hint=payload.patient_name_hint,
        patient_phone_hint=payload.patient_phone_hint,
        patient_email_hint=payload.patient_email_hint,
        scheduled_visit_at=payload.scheduled_visit_at,
        department=payload.department,
        visit_type=payload.visit_type,
        assigned_clinician=payload.assigned_clinician,
        status="invited",
    )
    db.add(session)
    db.flush()

    dispatch_n8n_event(
        db=db,
        event_type="intake.invite_created",
        intake_session_id=session.id,
        payload={
            "invite_token": session.invite_token,
            "patient_name": session.patient_name_hint,
            "patient_phone": session.patient_phone_hint,
            "patient_email": session.patient_email_hint,
            "department": session.department,
            "visit_type": session.visit_type,
            "created_by": auth.user.full_name,
        },
    )
    db.commit()
    db.refresh(session)

    return IntakeSessionSummary(
        id=session.id,
        invite_token=session.invite_token,
        patient_id=None,
        mrn=None,
        patient_name=session.patient_name_hint,
        patient_phone=session.patient_phone_hint,
        department=session.department,
        visit_type=session.visit_type,
        assigned_clinician=session.assigned_clinician,
        scheduled_visit_at=session.scheduled_visit_at,
        status=session.status,
        created_at=session.created_at,
    )


@router.get("/pre-checkin/{invite_token}")
def lookup_pre_checkin_invite(invite_token: str, db: Session = Depends(get_db)):
    """Public patient portal lookup by pre-check-in invite code."""
    session = db.scalar(select(IntakeSession).where(IntakeSession.invite_token == invite_token.strip().upper()))
    if not session:
        raise HTTPException(status_code=404, detail="Check-in token not found")
    return {
        "invite_token": session.invite_token,
        "patient_name_hint": session.patient_name_hint,
        "patient_phone_hint": session.patient_phone_hint,
        "patient_email_hint": session.patient_email_hint,
        "department": session.department,
        "visit_type": session.visit_type,
        "assigned_clinician": session.assigned_clinician,
        "scheduled_visit_at": session.scheduled_visit_at,
        "status": session.status,
    }


@router.post("/pre-checkin/submit", response_model=PreCheckInSubmitResponse, status_code=status.HTTP_201_CREATED)
def submit_pre_checkin(
    payload: PreCheckInSubmitRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Receive mobile digital pre-check-in form, consent signatures, and sync to PostgreSQL EHR."""
    now = datetime.now(timezone.utc)
    demo = payload.demographics

    session: IntakeSession | None = None
    if payload.invite_token:
        session = db.scalar(
            select(IntakeSession).where(IntakeSession.invite_token == payload.invite_token.strip().upper())
        )
        if not session:
            raise HTTPException(status_code=404, detail="Invalid pre-check-in invite token")

    patient: Patient | None = None
    if session and session.patient_id:
        patient = db.get(Patient, session.patient_id)
    if not patient:
        patient = db.scalar(
            select(Patient).where(
                Patient.first_name.ilike(demo.first_name),
                Patient.last_name.ilike(demo.last_name),
                Patient.date_of_birth == demo.date_of_birth,
            )
        )

    if patient:
        for field, value in demo.model_dump().items():
            setattr(patient, field, value)
    else:
        patient = Patient(mrn=_generate_mrn(db), **demo.model_dump())
        db.add(patient)
        db.flush()

    med = payload.medical_history
    existing_history = db.scalar(select(MedicalHistory).where(MedicalHistory.patient_id == patient.id))
    history_data = {
        "allergies": [a.model_dump() for a in med.allergies],
        "medications": [m.model_dump() for m in med.medications],
        "chronic_conditions": med.chronic_conditions,
        "surgical_history": [s.model_dump() for s in med.surgical_history],
        "family_history": med.family_history,
        "smoking_status": med.smoking_status,
        "alcohol_use": med.alcohol_use,
        "reason_for_visit": med.reason_for_visit,
        "pain_level": med.pain_level,
        "notes": med.notes,
    }
    if existing_history:
        for k, v in history_data.items():
            setattr(existing_history, k, v)
    else:
        db.add(MedicalHistory(patient_id=patient.id, **history_data))

    if payload.insurance:
        ins = payload.insurance
        existing_policy = db.scalar(
            select(InsurancePolicy).where(
                InsurancePolicy.patient_id == patient.id,
                InsurancePolicy.member_id == ins.member_id,
            )
        )
        if existing_policy:
            for k, v in ins.model_dump().items():
                setattr(existing_policy, k, v)
        else:
            db.add(InsurancePolicy(patient_id=patient.id, **ins.model_dump()))

    if not session:
        session = IntakeSession(
            invite_token=_generate_invite_token(),
            patient_id=patient.id,
            patient_name_hint=f"{demo.first_name} {demo.last_name}",
            patient_phone_hint=demo.phone,
            patient_email_hint=demo.email,
            department=payload.department,
            visit_type=payload.visit_type,
        )
        db.add(session)
        db.flush()
    else:
        session.patient_id = patient.id
        session.patient_name_hint = f"{demo.first_name} {demo.last_name}"
        session.patient_phone_hint = demo.phone
        session.patient_email_hint = demo.email

    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", "")[:512]
    for consent in payload.consents:
        db.add(
            ConsentRecord(
                patient_id=patient.id,
                intake_session_id=session.id,
                consent_type=consent.consent_type,
                accepted=consent.accepted,
                signer_name=consent.signer_name,
                signature_data_url=consent.signature_data_url,
                signed_at=now,
                ip_address=client_ip,
                user_agent=user_agent,
            )
        )

    db.flush()
    db.refresh(patient)
    sync_patient_to_ehr(db, patient)

    session.status = "pre_checked_in"
    session.pre_checkin_submitted_at = now
    session.ehr_synced_at = now
    db.add(session)
    db.flush()

    event = dispatch_n8n_event(
        db=db,
        event_type="intake.pre_checkin_submitted",
        intake_session_id=session.id,
        patient_id=patient.id,
        payload={
            "invite_token": session.invite_token,
            "mrn": patient.mrn,
            "patient_name": f"{patient.first_name} {patient.last_name}",
            "department": session.department,
            "visit_type": session.visit_type,
            "ehr_external_id": patient.ehr_external_id,
            "allergy_count": len(med.allergies),
            "consent_count": len(payload.consents),
            "has_insurance": payload.insurance is not None,
        },
    )

    db.commit()
    return PreCheckInSubmitResponse(
        intake_session_id=session.id,
        invite_token=session.invite_token,
        patient_id=patient.id,
        mrn=patient.mrn,
        status=session.status,
        ehr_sync_status=patient.ehr_sync_status,
        ehr_external_id=patient.ehr_external_id,
        workflow_event_id=event.id,
        submitted_at=now,
    )


@router.get("/sessions", response_model=List[IntakeSessionSummary])
def list_intake_sessions(
    status_filter: str | None = None,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(get_current_auth),
):
    stmt = (
        select(IntakeSession)
        .options(
            selectinload(IntakeSession.patient).selectinload(Patient.consent_records),
            selectinload(IntakeSession.ocr_scans),
        )
        .order_by(IntakeSession.created_at.desc())
    )
    if status_filter:
        stmt = stmt.where(IntakeSession.status == status_filter)

    sessions = db.scalars(stmt).all()
    if auth.user.role == "patient":
        sessions = [
            s for s in sessions if s.patient and s.patient.email == auth.user.email
        ]

    summaries: List[IntakeSessionSummary] = []
    for s in sessions:
        patient_name = (
            f"{s.patient.first_name} {s.patient.last_name}" if s.patient else s.patient_name_hint
        )
        patient_phone = (
            (s.patient.phone if auth.policy.can_view_demographics else "[RESTRICTED]")
            if s.patient
            else (s.patient_phone_hint if auth.policy.can_view_demographics else "[RESTRICTED]")
        )
        summaries.append(
            IntakeSessionSummary(
                id=s.id,
                invite_token=s.invite_token,
                patient_id=s.patient_id,
                mrn=s.patient.mrn if s.patient else None,
                patient_name=patient_name,
                patient_phone=patient_phone,
                department=s.department,
                visit_type=s.visit_type,
                assigned_clinician=s.assigned_clinician,
                scheduled_visit_at=s.scheduled_visit_at,
                status=s.status,
                ehr_sync_status=s.patient.ehr_sync_status if s.patient else None,
                ocr_scan_count=len(s.ocr_scans),
                consent_count=len(s.patient.consent_records) if s.patient else 0,
                pre_checkin_submitted_at=s.pre_checkin_submitted_at,
                checked_in_at=s.checked_in_at,
                created_at=s.created_at,
            )
        )
    return summaries


@router.get("/sessions/{session_id}", response_model=IntakeSessionDetail)
def get_intake_session_detail(
    session_id: UUID,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(get_current_auth),
):
    stmt = (
        select(IntakeSession)
        .where(IntakeSession.id == session_id)
        .options(
            selectinload(IntakeSession.patient).selectinload(Patient.medical_history),
            selectinload(IntakeSession.patient).selectinload(Patient.insurance_policies),
            selectinload(IntakeSession.patient).selectinload(Patient.consent_records),
            selectinload(IntakeSession.ocr_scans),
        )
    )
    session = db.scalar(stmt)
    if not session:
        raise HTTPException(status_code=404, detail="Intake session not found")

    if auth.user.role == "patient" and (
        not session.patient or session.patient.email != auth.user.email
    ):
        raise HTTPException(status_code=403, detail="Patients can only view their own intake session")

    patient_out = serialize_patient_for_role(session.patient, auth) if session.patient else None
    restricted = list(patient_out.restricted_sections) if patient_out else []

    if auth.policy.can_view_ocr_raw:
        ocr_scans = [OCRScanOut.model_validate(scan) for scan in session.ocr_scans]
    else:
        ocr_scans = []
        if "ocr_scans" not in restricted:
            restricted.append("ocr_scans")

    return IntakeSessionDetail(
        id=session.id,
        invite_token=session.invite_token,
        patient_name_hint=session.patient_name_hint,
        patient_phone_hint=session.patient_phone_hint if auth.policy.can_view_demographics else "[RESTRICTED]",
        patient_email_hint=session.patient_email_hint if auth.policy.can_view_demographics else "[RESTRICTED]",
        department=session.department,
        visit_type=session.visit_type,
        assigned_clinician=session.assigned_clinician,
        scheduled_visit_at=session.scheduled_visit_at,
        status=session.status,
        pre_checkin_submitted_at=session.pre_checkin_submitted_at,
        checked_in_at=session.checked_in_at,
        ehr_synced_at=session.ehr_synced_at,
        notes=session.notes,
        patient=patient_out,
        ocr_scans=ocr_scans,
        restricted_sections=restricted,
        created_at=session.created_at,
        updated_at=session.updated_at,
    )


@router.patch("/sessions/{session_id}/status", response_model=IntakeSessionSummary)
def update_intake_status(
    session_id: UUID,
    payload: IntakeStatusUpdateRequest,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_permission("can_manage_intake")),
):
    session = db.scalar(
        select(IntakeSession)
        .where(IntakeSession.id == session_id)
        .options(
            selectinload(IntakeSession.patient).selectinload(Patient.consent_records),
            selectinload(IntakeSession.ocr_scans),
        )
    )
    if not session:
        raise HTTPException(status_code=404, detail="Intake session not found")

    now = datetime.now(timezone.utc)
    session.status = payload.status
    if payload.notes is not None:
        session.notes = payload.notes
    if payload.status == "verified":
        session.verified_by_user_id = auth.user.id
    if payload.status == "checked_in":
        session.checked_in_at = now
        session.verified_by_user_id = session.verified_by_user_id or auth.user.id

    db.add(session)
    dispatch_n8n_event(
        db=db,
        event_type=f"intake.status_{payload.status}",
        intake_session_id=session.id,
        patient_id=session.patient_id,
        payload={
            "invite_token": session.invite_token,
            "new_status": payload.status,
            "updated_by": auth.user.full_name,
            "role": auth.user.role,
        },
    )
    db.commit()
    db.refresh(session)

    return IntakeSessionSummary(
        id=session.id,
        invite_token=session.invite_token,
        patient_id=session.patient_id,
        mrn=session.patient.mrn if session.patient else None,
        patient_name=f"{session.patient.first_name} {session.patient.last_name}" if session.patient else session.patient_name_hint,
        patient_phone=session.patient.phone if session.patient else session.patient_phone_hint,
        department=session.department,
        visit_type=session.visit_type,
        assigned_clinician=session.assigned_clinician,
        scheduled_visit_at=session.scheduled_visit_at,
        status=session.status,
        ehr_sync_status=session.patient.ehr_sync_status if session.patient else None,
        ocr_scan_count=len(session.ocr_scans),
        consent_count=len(session.patient.consent_records) if session.patient else 0,
        pre_checkin_submitted_at=session.pre_checkin_submitted_at,
        checked_in_at=session.checked_in_at,
        created_at=session.created_at,
    )


@router.get("/ocr/sample/{document_type}")
def download_sample_ocr_card(document_type: str):
    """Generate a real synthetic PNG ID or insurance card for instant live OCR testing."""
    if document_type not in {
        "drivers_license",
        "national_id",
        "passport",
        "insurance_card_front",
        "insurance_card_back",
    }:
        raise HTTPException(status_code=400, detail="Unsupported document_type")
    png_bytes = generate_sample_card_png(document_type)
    return Response(content=png_bytes, media_type="image/png")


@router.post("/ocr/scan", response_model=OCRScanOut, status_code=status.HTTP_201_CREATED)
async def scan_document_ocr(
    document_type: str = Form(...),
    intake_session_id: UUID | None = Form(default=None),
    patient_id: UUID | None = Form(default=None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_permission("can_verify_ocr")),
):
    allowed_types = {
        "drivers_license",
        "national_id",
        "passport",
        "insurance_card_front",
        "insurance_card_back",
    }
    if document_type not in allowed_types:
        raise HTTPException(status_code=400, detail=f"document_type must be one of {sorted(allowed_types)}")

    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    upload_dir = Path(settings.UPLOAD_DIR) / "ocr"
    upload_dir.mkdir(parents=True, exist_ok=True)
    safe_ext = Path(file.filename or "scan.png").suffix or ".png"
    stored_name = f"{uuid.uuid4()}{safe_ext}"
    stored_path = upload_dir / stored_name
    stored_path.write_bytes(image_bytes)

    try:
        ocr_result = run_document_ocr(image_bytes, document_type)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Failed to process image via OCR: {exc}") from exc

    if intake_session_id and not patient_id:
        session = db.get(IntakeSession, intake_session_id)
        if session:
            patient_id = session.patient_id

    scan = OCRScanRecord(
        intake_session_id=intake_session_id,
        patient_id=patient_id,
        document_type=document_type,
        image_filename=file.filename or stored_name,
        image_path=str(stored_path),
        ocr_engine=ocr_result["ocr_engine"],
        raw_text=ocr_result["raw_text"],
        extracted_fields=ocr_result["extracted_fields"],
        field_confidences=ocr_result["field_confidences"],
        average_confidence=ocr_result["average_confidence"],
        needs_manual_review=ocr_result["needs_manual_review"],
        verification_status="pending_review",
    )
    db.add(scan)
    db.flush()

    dispatch_n8n_event(
        db=db,
        event_type="intake.ocr_scanned",
        intake_session_id=intake_session_id,
        patient_id=patient_id,
        payload={
            "scan_id": str(scan.id),
            "document_type": document_type,
            "average_confidence": scan.average_confidence,
            "needs_manual_review": scan.needs_manual_review,
            "scanned_by": auth.user.full_name,
        },
    )
    db.commit()
    db.refresh(scan)
    return scan


@router.get("/ocr/{scan_id}/image")
def get_ocr_scan_image(
    scan_id: UUID,
    db: Session = Depends(get_db),
    _: AuthContext = Depends(require_permission("can_view_ocr_raw")),
):
    scan = db.get(OCRScanRecord, scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail="OCR scan not found")
    path = Path(scan.image_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Scan image file missing on disk")
    return FileResponse(path)


@router.post("/ocr/{scan_id}/verify", response_model=OCRScanOut)
def verify_ocr_scan(
    scan_id: UUID,
    payload: OCRVerifyRequest,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_permission("can_verify_ocr")),
):
    scan = db.get(OCRScanRecord, scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail="OCR scan not found")

    now = datetime.now(timezone.utc)
    scan.verified_fields = payload.verified_fields
    scan.verification_status = "verified"
    scan.needs_manual_review = False
    scan.verified_by_user_id = auth.user.id
    scan.verified_at = now

    target_session_id = payload.intake_session_id or scan.intake_session_id
    target_patient_id = payload.patient_id or scan.patient_id
    if target_session_id and not target_patient_id:
        session = db.get(IntakeSession, target_session_id)
        if session:
            target_patient_id = session.patient_id

    scan.intake_session_id = target_session_id
    scan.patient_id = target_patient_id

    if payload.apply_to_patient and target_patient_id:
        patient = db.scalar(
            select(Patient)
            .where(Patient.id == target_patient_id)
            .options(
                selectinload(Patient.medical_history),
                selectinload(Patient.insurance_policies),
                selectinload(Patient.consent_records),
            )
        )
        if patient:
            fields = payload.verified_fields
            if scan.document_type in {"drivers_license", "national_id", "passport"}:
                if fields.get("first_name"):
                    patient.first_name = str(fields["first_name"]).strip()
                if fields.get("last_name"):
                    patient.last_name = str(fields["last_name"]).strip()
                parsed_dob = _parse_date_flexible(fields.get("date_of_birth"))
                if parsed_dob:
                    patient.date_of_birth = parsed_dob
                if fields.get("address"):
                    patient.address_line1 = str(fields["address"]).strip()
            else:
                payer_name = str(fields.get("payer_name") or "").strip()
                member_id = str(fields.get("member_id") or "").strip()
                if payer_name and member_id:
                    existing_ins = db.scalar(
                        select(InsurancePolicy).where(
                            InsurancePolicy.patient_id == patient.id,
                            InsurancePolicy.member_id == member_id,
                        )
                    )
                    ins_updates: Dict[str, Any] = {
                        "payer_name": payer_name,
                        "member_id": member_id,
                        "group_number": fields.get("group_number"),
                        "plan_type": fields.get("plan_type"),
                        "policy_holder_name": fields.get("policy_holder_name"),
                        "rx_bin": fields.get("rx_bin"),
                        "rx_pcn": fields.get("rx_pcn"),
                        "copay_primary": fields.get("copay_primary"),
                        "copay_specialist": fields.get("copay_specialist"),
                        "effective_date": fields.get("effective_date"),
                        "verification_status": "verified",
                    }
                    if existing_ins:
                        for k, v in ins_updates.items():
                            if v is not None:
                                setattr(existing_ins, k, v)
                    else:
                        db.add(InsurancePolicy(patient_id=patient.id, **ins_updates))

            db.flush()
            db.refresh(patient)
            sync_patient_to_ehr(db, patient)

    if target_session_id:
        session = db.get(IntakeSession, target_session_id)
        if session and session.status in {"invited", "pre_checked_in", "ocr_pending"}:
            session.status = "verified"
            session.verified_by_user_id = auth.user.id
            session.ehr_synced_at = now
            db.add(session)

    dispatch_n8n_event(
        db=db,
        event_type="intake.ocr_verified",
        intake_session_id=target_session_id,
        patient_id=target_patient_id,
        payload={
            "scan_id": str(scan.id),
            "document_type": scan.document_type,
            "verified_by": auth.user.full_name,
            "applied_to_patient": payload.apply_to_patient,
        },
    )
    db.commit()
    db.refresh(scan)
    return scan


@router.get("/workflow-events", response_model=List[WorkflowEventOut])
def list_workflow_events(
    limit: int = 50,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(get_current_auth),
):
    if not (auth.policy.can_view_audit_logs or auth.policy.can_manage_intake):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Role lacks permission to inspect workflow automation events",
        )
    stmt = select(WorkflowEvent).order_by(WorkflowEvent.created_at.desc()).limit(min(limit, 200))
    return list(db.scalars(stmt).all())


@router.post("/n8n/callback", status_code=status.HTTP_202_ACCEPTED)
def receive_n8n_callback(
    payload: N8NCallbackPayload,
    x_hospital_webhook_secret: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    """Callback webhook invoked by n8n workflows after downstream EHR/SMS automation steps."""
    if x_hospital_webhook_secret != settings.N8N_WEBHOOK_SECRET:
        raise HTTPException(status_code=401, detail="Invalid webhook secret")

    if payload.patient_id and payload.ehr_external_id:
        patient = db.get(Patient, payload.patient_id)
        if patient:
            patient.ehr_external_id = payload.ehr_external_id
            patient.ehr_sync_status = "synced"
            db.add(patient)

    if payload.intake_session_id and payload.status:
        session = db.get(IntakeSession, payload.intake_session_id)
        if session:
            session.status = payload.status
            db.add(session)

    event = WorkflowEvent(
        module="patient_intake",
        event_type=f"n8n.callback.{payload.event_type}",
        intake_session_id=payload.intake_session_id,
        patient_id=payload.patient_id,
        payload=payload.model_dump(mode="json"),
        target_url="/api/v1/intake/n8n/callback",
        delivery_status="callback_received",
        http_status=202,
        response_body=payload.message,
    )
    db.add(event)
    db.commit()
    return {"status": "accepted", "event_id": str(event.id)}
