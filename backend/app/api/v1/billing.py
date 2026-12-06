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
from app.models.billing import EligibilityVerification, MedicalClaim, PriorAuthorization
from app.models.intake import WorkflowEvent
from app.schemas.billing import (
    ClaimCreateRequest,
    ClaimUpdateCodesRequest,
    CodingSuggestRequest,
    CodingSuggestResponse,
    EligibilityCheckRequest,
    EligibilityVerificationOut,
    MedicalClaimOut,
    PriorAuthCreateRequest,
    PriorAuthOut,
)
from app.schemas.intake import WorkflowEventOut
from app.services.billing_engine import (
    auto_fix_claim_modifiers,
    poll_prior_authorization,
    run_48h_eligibility_sweep,
    scrub_medical_claim,
    suggest_medical_codes,
    verify_insurance_eligibility,
)
from app.services.n8n_client import dispatch_n8n_event


router = APIRouter(prefix="/billing", tags=["Module 3: Revenue Cycle & Insurance Billing"])


@router.get("/eligibility", response_model=List[EligibilityVerificationOut])
def list_eligibility_verifications(
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(get_current_auth),
):
    if not (auth.policy.can_verify_eligibility or auth.policy.can_manage_claims):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Role lacks authority to view insurance eligibility records",
        )
    stmt = select(EligibilityVerification).order_by(EligibilityVerification.checked_at.desc())
    return list(db.scalars(stmt).all())


@router.post(
    "/eligibility/verify",
    response_model=EligibilityVerificationOut,
    status_code=status.HTTP_201_CREATED,
)
def run_single_eligibility_check(
    payload: EligibilityCheckRequest,
    db: Session = Depends(get_db),
    _: AuthContext = Depends(require_permission("can_verify_eligibility")),
):
    record = verify_insurance_eligibility(
        db,
        appointment_id=payload.appointment_id,
        patient_id=payload.patient_id,
        patient_name=payload.patient_name,
        payer_name=payload.payer_name,
        member_id=payload.member_id,
        service_date=payload.service_date,
        verification_window=payload.verification_window,
    )
    db.commit()
    db.refresh(record)
    return record


@router.post("/eligibility/sweep-48h", response_model=List[EligibilityVerificationOut])
def trigger_48h_eligibility_sweep(
    db: Session = Depends(get_db),
    _: AuthContext = Depends(require_permission("can_verify_eligibility")),
):
    """Run automated 48-hour pre-appointment eligibility verification sweep."""
    records = run_48h_eligibility_sweep(db)
    db.commit()
    for r in records:
        db.refresh(r)
    return records


@router.post("/coding/suggest", response_model=CodingSuggestResponse)
def ai_suggest_codes(
    payload: CodingSuggestRequest,
    auth: AuthContext = Depends(get_current_auth),
):
    if not (auth.policy.can_manage_claims or auth.user.role in {"physician", "super_admin"}):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Role lacks authority to run AI medical coding assistant",
        )
    result = suggest_medical_codes(
        clinical_notes=payload.clinical_notes,
        visit_type=payload.visit_type,
        department=payload.department,
    )
    return CodingSuggestResponse(**result)


@router.get("/claims", response_model=List[MedicalClaimOut])
def list_claims(
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_permission("can_manage_claims")),
):
    stmt = select(MedicalClaim).order_by(MedicalClaim.created_at.desc())
    return list(db.scalars(stmt).all())


@router.post("/claims", response_model=MedicalClaimOut, status_code=status.HTTP_201_CREATED)
def create_and_scrub_claim(
    payload: ClaimCreateRequest,
    db: Session = Depends(get_db),
    _: AuthContext = Depends(require_permission("can_manage_claims")),
):
    icd_list = [i.model_dump() for i in payload.icd10_codes]
    cpt_list = [c.model_dump() for c in payload.cpt_codes]
    rationale = "Manually specified codes."

    if payload.auto_code_from_notes and (not icd_list or not cpt_list):
        suggested = suggest_medical_codes(payload.clinical_notes)
        if not icd_list:
            icd_list = suggested["icd10_codes"]
        if not cpt_list:
            cpt_list = suggested["cpt_codes"]
        rationale = suggested["rationale"]

    claim = MedicalClaim(
        claim_number=f"CLM-{datetime.now(timezone.utc).year}-{secrets.token_hex(2).upper()}",
        patient_id=payload.patient_id,
        appointment_id=payload.appointment_id,
        patient_name=payload.patient_name,
        payer_name=payload.payer_name,
        member_id=payload.member_id.upper(),
        rendering_provider=payload.rendering_provider,
        clinical_notes=payload.clinical_notes,
        icd10_codes=icd_list,
        cpt_codes=cpt_list,
        ai_coding_rationale=rationale,
    )
    db.add(claim)
    db.flush()
    scrub_medical_claim(db, claim)
    db.commit()
    db.refresh(claim)
    return claim


@router.patch("/claims/{claim_id}/codes", response_model=MedicalClaimOut)
def update_claim_codes_and_rescrub(
    claim_id: UUID,
    payload: ClaimUpdateCodesRequest,
    db: Session = Depends(get_db),
    _: AuthContext = Depends(require_permission("can_manage_claims")),
):
    claim = db.get(MedicalClaim, claim_id)
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    if payload.icd10_codes is not None:
        claim.icd10_codes = [i.model_dump() for i in payload.icd10_codes]
    if payload.cpt_codes is not None:
        claim.cpt_codes = [c.model_dump() for c in payload.cpt_codes]
    if payload.clinical_notes is not None:
        claim.clinical_notes = payload.clinical_notes
    scrub_medical_claim(db, claim)
    db.commit()
    db.refresh(claim)
    return claim


@router.post("/claims/{claim_id}/auto-fix", response_model=MedicalClaimOut)
def auto_fix_claim(
    claim_id: UUID,
    db: Session = Depends(get_db),
    _: AuthContext = Depends(require_permission("can_manage_claims")),
):
    claim = db.get(MedicalClaim, claim_id)
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    auto_fix_claim_modifiers(db, claim)
    db.commit()
    db.refresh(claim)
    return claim


@router.post("/claims/{claim_id}/submit", response_model=MedicalClaimOut)
def submit_clean_claim(
    claim_id: UUID,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_permission("can_manage_claims")),
):
    claim = db.get(MedicalClaim, claim_id)
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    scrub_medical_claim(db, claim)
    errors = [i for i in claim.scrub_issues if i.get("severity") == "error"]
    if errors:
        db.commit()
        raise HTTPException(
            status_code=422,
            detail=f"Claim {claim.claim_number} has {len(errors)} scrubber error(s); resolve before submission.",
        )

    now = datetime.now(timezone.utc)
    claim.status = "submitted"
    claim.submitted_at = now
    db.add(claim)
    db.flush()

    dispatch_n8n_event(
        db=db,
        module="revenue_cycle",
        event_type="billing.claim_submitted",
        patient_id=claim.patient_id,
        payload={
            "claim_id": str(claim.id),
            "claim_number": claim.claim_number,
            "payer_name": claim.payer_name,
            "total_charge": claim.total_charge,
            "scrub_score": claim.scrub_score,
            "submitted_by": auth.user.full_name,
        },
    )
    db.commit()
    db.refresh(claim)
    return claim


@router.get("/prior-auths", response_model=List[PriorAuthOut])
def list_prior_authorizations(
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(get_current_auth),
):
    if not (auth.policy.can_manage_prior_auth or auth.policy.can_manage_claims):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Role lacks authority to view prior authorizations",
        )
    stmt = select(PriorAuthorization).order_by(PriorAuthorization.created_at.desc())
    return list(db.scalars(stmt).all())


@router.post("/prior-auths", response_model=PriorAuthOut, status_code=status.HTTP_201_CREATED)
def submit_prior_authorization(
    payload: PriorAuthCreateRequest,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_permission("can_manage_prior_auth")),
):
    now = datetime.now(timezone.utc)
    pa = PriorAuthorization(
        auth_reference=f"PA-{now.year}-{secrets.token_hex(2).upper()}",
        patient_id=payload.patient_id,
        appointment_id=payload.appointment_id,
        patient_name=payload.patient_name,
        payer_name=payload.payer_name,
        member_id=payload.member_id.upper(),
        procedure_name=payload.procedure_name,
        cpt_code=payload.cpt_code.upper(),
        icd10_code=payload.icd10_code.upper(),
        ordering_provider=payload.ordering_provider,
        clinical_justification=payload.clinical_justification,
        portal_name=payload.portal_name,
        status="submitted",
        submitted_at=now,
        status_history=[
            {
                "timestamp": now.isoformat(),
                "status": "submitted",
                "note": f"Electronic 278 form submitted to {payload.portal_name} by {auth.user.full_name}.",
            }
        ],
    )
    db.add(pa)
    db.flush()

    dispatch_n8n_event(
        db=db,
        module="revenue_cycle",
        event_type="billing.prior_auth_submitted",
        patient_id=pa.patient_id,
        payload={
            "prior_auth_id": str(pa.id),
            "auth_reference": pa.auth_reference,
            "procedure_name": pa.procedure_name,
            "cpt_code": pa.cpt_code,
            "payer_name": pa.payer_name,
        },
    )
    db.commit()
    db.refresh(pa)
    return pa


@router.post("/prior-auths/{pa_id}/poll", response_model=PriorAuthOut)
def poll_prior_auth_status(
    pa_id: UUID,
    db: Session = Depends(get_db),
    _: AuthContext = Depends(require_permission("can_manage_prior_auth")),
):
    pa = db.get(PriorAuthorization, pa_id)
    if not pa:
        raise HTTPException(status_code=404, detail="Prior authorization not found")
    poll_prior_authorization(db, pa)
    db.commit()
    db.refresh(pa)
    return pa


@router.get("/workflow-events", response_model=List[WorkflowEventOut])
def list_billing_events(
    limit: int = 30,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(get_current_auth),
):
    if not (
        auth.policy.can_view_audit_logs
        or auth.policy.can_manage_claims
        or auth.policy.can_verify_eligibility
        or auth.policy.can_manage_prior_auth
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Role lacks permission to view revenue cycle workflow events",
        )
    stmt = (
        select(WorkflowEvent)
        .where(WorkflowEvent.module == "revenue_cycle")
        .order_by(WorkflowEvent.created_at.desc())
        .limit(min(limit, 200))
    )
    return list(db.scalars(stmt).all())


@router.post("/n8n/callback", status_code=status.HTTP_202_ACCEPTED)
def receive_billing_n8n_callback(
    payload: dict,
    x_hospital_webhook_secret: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    if x_hospital_webhook_secret != settings.N8N_WEBHOOK_SECRET:
        raise HTTPException(status_code=401, detail="Invalid webhook secret")

    event = WorkflowEvent(
        module="revenue_cycle",
        event_type=f"n8n.callback.{payload.get('event_type', 'ack')}",
        payload=payload,
        target_url="/api/v1/billing/n8n/callback",
        delivery_status="callback_received",
        http_status=202,
        response_body=str(payload.get("message", "Billing n8n callback recorded")),
    )
    db.add(event)
    db.commit()
    return {"status": "accepted", "event_id": str(event.id)}
