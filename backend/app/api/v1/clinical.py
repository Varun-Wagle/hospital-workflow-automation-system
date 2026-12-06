from datetime import datetime, timezone
import secrets
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import AuthContext, get_current_auth, require_permission
from app.core.config import settings
from app.core.database import get_db
from app.models.clinical import ClinicalNote, LabResult
from app.models.intake import WorkflowEvent
from app.schemas.clinical import (
    AmbientScribeRequest,
    ClinicalNoteOut,
    ClinicalNoteUpdateRequest,
    LabAcknowledgeRequest,
    LabResultIngestRequest,
    LabResultOut,
)
from app.schemas.intake import WorkflowEventOut
from app.services.clinical_engine import evaluate_and_route_lab, synthesize_soap_and_discharge
from app.services.n8n_client import dispatch_n8n_event


router = APIRouter(prefix="/clinical", tags=["Module 4: Clinical Documentation & Triage Support"])


@router.get("/notes", response_model=List[ClinicalNoteOut])
def list_clinical_notes(
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_permission("can_view_clinical_notes")),
):
    stmt = select(ClinicalNote).order_by(ClinicalNote.created_at.desc())
    notes = list(db.scalars(stmt).all())
    if auth.user.role == "patient":
        notes = [n for n in notes if n.status == "signed"]
    return notes


@router.post("/notes/ambient-scribe", response_model=ClinicalNoteOut, status_code=status.HTTP_201_CREATED)
def draft_soap_from_ambient_scribe(
    payload: AmbientScribeRequest,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_permission("can_view_clinical_notes")),
):
    if auth.user.role == "patient":
        raise HTTPException(status_code=403, detail="Patients cannot generate clinician SOAP notes")

    synthesized = synthesize_soap_and_discharge(
        transcript=payload.transcript,
        patient_name=payload.patient_name,
        encounter_type=payload.encounter_type,
        department=payload.department,
    )

    note = ClinicalNote(
        note_number=f"SOAP-{datetime.now(timezone.utc).year}-{secrets.token_hex(2).upper()}",
        patient_id=payload.patient_id,
        appointment_id=payload.appointment_id,
        patient_name=payload.patient_name,
        patient_email=payload.patient_email,
        department=payload.department,
        encounter_type=payload.encounter_type,
        clinician_name=payload.clinician_name,
        raw_transcript=payload.transcript,
        vitals=synthesized["vitals"],
        soap_subjective=synthesized["soap_subjective"],
        soap_objective=synthesized["soap_objective"],
        soap_assessment=synthesized["soap_assessment"],
        soap_plan=synthesized["soap_plan"],
        discharge_summary=synthesized["discharge_summary"],
        status="pending_review",
    )
    db.add(note)
    db.flush()

    dispatch_n8n_event(
        db=db,
        module="clinical_triage",
        event_type="clinical.soap_drafted",
        patient_id=note.patient_id,
        payload={
            "note_id": str(note.id),
            "note_number": note.note_number,
            "patient_name": note.patient_name,
            "department": note.department,
            "clinician_name": note.clinician_name,
            "vitals_detected": len(note.vitals),
        },
    )
    db.commit()
    db.refresh(note)
    return note


@router.patch("/notes/{note_id}", response_model=ClinicalNoteOut)
def update_draft_clinical_note(
    note_id: UUID,
    payload: ClinicalNoteUpdateRequest,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_permission("can_view_clinical_notes")),
):
    if auth.user.role == "patient":
        raise HTTPException(status_code=403, detail="Patients cannot edit clinical notes")
    note = db.get(ClinicalNote, note_id)
    if not note:
        raise HTTPException(status_code=404, detail="Clinical note not found")
    if note.status == "signed":
        raise HTTPException(status_code=400, detail="Signed clinical notes are locked and immutable")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(note, field, value)

    db.add(note)
    db.commit()
    db.refresh(note)
    return note


@router.post("/notes/{note_id}/sign", response_model=ClinicalNoteOut)
def sign_off_clinical_note(
    note_id: UUID,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_permission("can_sign_clinical_notes")),
):
    note = db.get(ClinicalNote, note_id)
    if not note:
        raise HTTPException(status_code=404, detail="Clinical note not found")
    if note.status == "signed":
        raise HTTPException(status_code=400, detail="Note is already signed")

    now = datetime.now(timezone.utc)
    note.status = "signed"
    note.signed_by_user_id = auth.user.id
    note.signed_by_name = auth.user.full_name
    note.signed_at = now
    db.add(note)
    db.flush()

    dispatch_n8n_event(
        db=db,
        module="clinical_triage",
        event_type="clinical.note_signed",
        patient_id=note.patient_id,
        payload={
            "note_id": str(note.id),
            "note_number": note.note_number,
            "patient_name": note.patient_name,
            "signed_by": auth.user.full_name,
            "signed_at": now.isoformat(),
        },
    )
    db.commit()
    db.refresh(note)
    return note


@router.get("/labs", response_model=List[LabResultOut])
def list_lab_results(
    severity: str | None = None,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(get_current_auth),
):
    if not (
        auth.policy.can_view_clinical_notes
        or auth.policy.can_manage_lab_routing
        or auth.user.role == "patient"
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Role lacks authority to view clinical lab results",
        )
    stmt = select(LabResult).order_by(LabResult.created_at.desc())
    if severity:
        stmt = stmt.where(LabResult.severity == severity)
    labs = list(db.scalars(stmt).all())

    if auth.user.role == "patient":
        labs = [lab for lab in labs if lab.portal_released]
    return labs


@router.post("/labs/ingest", response_model=LabResultOut, status_code=status.HTTP_201_CREATED)
def ingest_and_route_lab_result(
    payload: LabResultIngestRequest,
    db: Session = Depends(get_db),
    _: AuthContext = Depends(require_permission("can_manage_lab_routing")),
):
    now = datetime.now(timezone.utc)
    severity, low, high, panel, routing, summary, portal_released = evaluate_and_route_lab(
        test_name=payload.test_name,
        value=payload.value,
        unit=payload.unit,
        reference_low=payload.reference_low,
        reference_high=payload.reference_high,
    )

    lab = LabResult(
        accession_number=f"LAB-{now.year}-{secrets.token_hex(2).upper()}",
        patient_id=payload.patient_id,
        patient_name=payload.patient_name,
        patient_email=payload.patient_email,
        ordering_provider=payload.ordering_provider,
        test_panel=panel or payload.test_panel,
        test_name=payload.test_name,
        value=payload.value,
        unit=payload.unit,
        reference_low=low,
        reference_high=high,
        severity=severity,
        routing_destination=routing,
        plain_language_summary=summary,
        portal_released=portal_released,
        portal_released_at=now if portal_released else None,
        collected_at=now,
    )
    db.add(lab)
    db.flush()

    event_type = (
        "clinical.critical_lab_alert"
        if severity == "critical"
        else "clinical.abnormal_lab_flagged"
        if severity == "abnormal"
        else "clinical.normal_lab_routed"
    )
    dispatch_n8n_event(
        db=db,
        module="clinical_triage",
        event_type=event_type,
        patient_id=lab.patient_id,
        payload={
            "lab_id": str(lab.id),
            "accession_number": lab.accession_number,
            "patient_name": lab.patient_name,
            "test_name": lab.test_name,
            "value": lab.value,
            "unit": lab.unit,
            "severity": lab.severity,
            "routing_destination": lab.routing_destination,
            "portal_released": lab.portal_released,
        },
    )
    db.commit()
    db.refresh(lab)
    return lab


@router.post("/labs/{lab_id}/acknowledge", response_model=LabResultOut)
def acknowledge_lab_alert(
    lab_id: UUID,
    payload: LabAcknowledgeRequest,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_permission("can_manage_lab_routing")),
):
    lab = db.get(LabResult, lab_id)
    if not lab:
        raise HTTPException(status_code=404, detail="Lab result not found")

    now = datetime.now(timezone.utc)
    lab.critical_acknowledged = True
    lab.acknowledged_by_name = auth.user.full_name
    lab.acknowledged_at = now
    lab.clinical_action_note = payload.clinical_action_note
    if payload.release_to_portal:
        lab.portal_released = True
        lab.portal_released_at = now

    db.add(lab)
    db.flush()

    dispatch_n8n_event(
        db=db,
        module="clinical_triage",
        event_type="clinical.lab_acknowledged",
        patient_id=lab.patient_id,
        payload={
            "lab_id": str(lab.id),
            "accession_number": lab.accession_number,
            "acknowledged_by": auth.user.full_name,
            "portal_released": lab.portal_released,
        },
    )
    db.commit()
    db.refresh(lab)
    return lab


@router.get("/workflow-events", response_model=List[WorkflowEventOut])
def list_clinical_events(
    limit: int = 30,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(get_current_auth),
):
    if not (
        auth.policy.can_view_audit_logs
        or auth.policy.can_view_clinical_notes
        or auth.policy.can_manage_lab_routing
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Role lacks permission to view clinical workflow events",
        )
    stmt = (
        select(WorkflowEvent)
        .where(WorkflowEvent.module == "clinical_triage")
        .order_by(WorkflowEvent.created_at.desc())
        .limit(min(limit, 200))
    )
    return list(db.scalars(stmt).all())


@router.post("/n8n/callback", status_code=status.HTTP_202_ACCEPTED)
def receive_clinical_n8n_callback(
    payload: dict,
    x_hospital_webhook_secret: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    if x_hospital_webhook_secret != settings.N8N_WEBHOOK_SECRET:
        raise HTTPException(status_code=401, detail="Invalid webhook secret")

    event = WorkflowEvent(
        module="clinical_triage",
        event_type=f"n8n.callback.{payload.get('event_type', 'ack')}",
        payload=payload,
        target_url="/api/v1/clinical/n8n/callback",
        delivery_status="callback_received",
        http_status=202,
        response_body=str(payload.get("message", "Clinical n8n callback recorded")),
    )
    db.add(event)
    db.commit()
    return {"status": "accepted", "event_id": str(event.id)}
