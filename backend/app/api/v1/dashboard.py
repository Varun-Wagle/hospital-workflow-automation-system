from datetime import datetime, timezone
from typing import Any, Dict, List

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import AuthContext, get_current_auth
from app.core.database import get_db
from app.models.billing import EligibilityVerification, MedicalClaim, PriorAuthorization
from app.models.clinical import ClinicalNote, LabResult
from app.models.intake import IntakeSession, OCRScanRecord, WorkflowEvent
from app.models.operations import (
    HospitalBed,
    HousekeepingTask,
    InventoryItem,
    PurchaseOrder,
    UtilityComplianceLog,
)
from app.models.patient import Patient
from app.models.scheduling import Appointment, ShiftSwapRequest, StaffShift, WaitlistEntry


router = APIRouter(prefix="/dashboard", tags=["Unified Live Operations Dashboard"])


@router.get("/live")
def get_live_dashboard_snapshot(
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(get_current_auth),
) -> Dict[str, Any]:
    """Return a real-time, authority-scoped operational snapshot across all 5 hospital modules."""
    policy = auth.policy
    role = auth.user.role
    alerts: List[Dict[str, Any]] = []

    # 1. Module 1: Patient Intake & Registration
    intake_visible = policy.can_view_demographics or policy.can_manage_intake
    if intake_visible:
        intake_sessions = list(db.scalars(select(IntakeSession)).all())
        ocr_pending = db.scalar(
            select(func.count(OCRScanRecord.id)).where(OCRScanRecord.verification_status == "pending_review")
        ) or 0
        patients_synced = db.scalar(
            select(func.count(Patient.id)).where(Patient.ehr_sync_status == "synced")
        ) or 0
        pre_checked_in = sum(1 for s in intake_sessions if s.status == "pre_checked_in")
        checked_in = sum(1 for s in intake_sessions if s.status == "checked_in")
        invited = sum(1 for s in intake_sessions if s.status == "invited")

        if ocr_pending > 0 and policy.can_verify_ocr:
            alerts.append(
                {
                    "id": "alert-ocr-pending",
                    "severity": "warning",
                    "module": "Module 1: Intake",
                    "title": f"{ocr_pending} OCR scan(s) awaiting manual verification",
                    "href": "/intake",
                }
            )

        mod1 = {
            "authorized": True,
            "total_sessions": len(intake_sessions),
            "invited": invited,
            "pre_checked_in": pre_checked_in,
            "checked_in": checked_in,
            "ocr_pending_review": ocr_pending,
            "ehr_synced_patients": patients_synced,
        }
    else:
        mod1 = {"authorized": False, "required_permission": "can_manage_intake / can_view_demographics"}

    # 2. Module 2: Appointment & Staff Scheduling
    sched_visible = policy.can_manage_appointments or policy.can_manage_roster or policy.can_approve_shift_swaps or role in {"nurse", "physician", "front_desk"}
    if sched_visible:
        appts = list(db.scalars(select(Appointment)).all())
        waiting_wl = db.scalar(
            select(func.count(WaitlistEntry.id)).where(WaitlistEntry.status == "waiting")
        ) or 0
        total_shifts = db.scalar(select(func.count(StaffShift.id))) or 0
        pending_swaps = db.scalar(
            select(func.count(ShiftSwapRequest.id)).where(ShiftSwapRequest.status == "pending_approval")
        ) or 0

        if pending_swaps > 0 and policy.can_approve_shift_swaps:
            alerts.append(
                {
                    "id": "alert-swaps-pending",
                    "severity": "info",
                    "module": "Module 2: Scheduling",
                    "title": f"{pending_swaps} clinician shift-swap request(s) awaiting approval",
                    "href": "/scheduling",
                }
            )

        mod2 = {
            "authorized": True,
            "total_appointments": len(appts),
            "confirmed": sum(1 for a in appts if a.status == "confirmed"),
            "reminded": sum(1 for a in appts if a.status == "reminded"),
            "backfilled": sum(1 for a in appts if a.status == "backfilled"),
            "waitlist_waiting": waiting_wl,
            "scheduled_shifts": total_shifts,
            "pending_shift_swaps": pending_swaps,
        }
    else:
        mod2 = {"authorized": False, "required_permission": "can_manage_appointments / can_manage_roster"}

    # 3. Module 3: Revenue Cycle & Insurance Billing
    billing_visible = policy.can_verify_eligibility or policy.can_manage_claims or policy.can_manage_prior_auth
    if billing_visible:
        eligs = list(db.scalars(select(EligibilityVerification)).all()) if (policy.can_verify_eligibility or policy.can_manage_claims) else []
        claims = list(db.scalars(select(MedicalClaim)).all()) if policy.can_manage_claims else []
        pas = list(db.scalars(select(PriorAuthorization)).all()) if (policy.can_manage_prior_auth or policy.can_manage_claims) else []

        scrub_failed = sum(1 for c in claims if c.status == "scrub_failed")
        inactive_elig = sum(1 for e in eligs if not e.coverage_active)
        if scrub_failed > 0:
            alerts.append(
                {
                    "id": "alert-scrub-failed",
                    "severity": "warning",
                    "module": "Module 3: Billing",
                    "title": f"{scrub_failed} claim(s) flagged by scrubber before insurer submission",
                    "href": "/billing",
                }
            )
        if inactive_elig > 0:
            alerts.append(
                {
                    "id": "alert-inactive-elig",
                    "severity": "warning",
                    "module": "Module 3: Billing",
                    "title": f"{inactive_elig} patient eligibility check(s) returned inactive coverage",
                    "href": "/billing",
                }
            )

        mod3 = {
            "authorized": True,
            "can_view_claims": policy.can_manage_claims,
            "eligibility_active": sum(1 for e in eligs if e.coverage_active),
            "eligibility_inactive": inactive_elig,
            "claims_scrub_failed": scrub_failed,
            "claims_ready": sum(1 for c in claims if c.status == "ready_to_submit"),
            "claims_submitted": sum(1 for c in claims if c.status == "submitted"),
            "claims_total_value": round(sum(c.total_charge for c in claims), 2),
            "prior_auth_pending": sum(1 for p in pas if p.status in {"submitted", "pending_payer"}),
            "prior_auth_approved": sum(1 for p in pas if p.status == "approved"),
        }
    else:
        mod3 = {"authorized": False, "required_permission": "can_verify_eligibility / can_manage_claims"}

    # 4. Module 4: Clinical Documentation & Triage Support
    clinical_visible = policy.can_view_clinical_notes or policy.can_manage_lab_routing
    if clinical_visible:
        notes = list(db.scalars(select(ClinicalNote)).all()) if policy.can_view_clinical_notes else []
        labs = list(db.scalars(select(LabResult)).all())
        if role == "patient":
            notes = [n for n in notes if n.status == "signed"]
            labs = [l for l in labs if l.portal_released]

        unack_critical = [l for l in labs if l.severity == "critical" and not l.critical_acknowledged]
        for crit in unack_critical[:3]:
            alerts.append(
                {
                    "id": f"alert-crit-lab-{crit.id}",
                    "severity": "critical",
                    "module": "Module 4: Clinical",
                    "title": f"CRITICAL LAB: {crit.test_name} {crit.value} {crit.unit} for {crit.patient_name}",
                    "href": "/clinical",
                }
            )

        mod4 = {
            "authorized": True,
            "notes_pending_review": sum(1 for n in notes if n.status == "pending_review"),
            "notes_signed": sum(1 for n in notes if n.status == "signed"),
            "critical_labs_unacknowledged": len(unack_critical),
            "normal_labs_portal_released": sum(1 for l in labs if l.severity == "normal" and l.portal_released),
            "total_labs": len(labs),
        }
    else:
        mod4 = {"authorized": False, "required_permission": "can_view_clinical_notes / can_manage_lab_routing"}

    # 5. Module 5: Supply Chain, Beds & Compliance
    ops_visible = (
        policy.can_manage_inventory
        or policy.can_manage_bed_discharge
        or policy.can_manage_facility_compliance
        or policy.can_view_audit_logs
        or role in {"nurse", "physician"}
    )
    if ops_visible:
        beds = list(db.scalars(select(HospitalBed)).all())
        evs_pending = db.scalar(
            select(func.count(HousekeepingTask.id)).where(HousekeepingTask.status != "completed")
        ) or 0
        inv_items = list(db.scalars(select(InventoryItem)).all())
        low_stock = [i for i in inv_items if i.quantity_on_hand <= i.par_level]
        open_pos = db.scalar(
            select(func.count(PurchaseOrder.id)).where(PurchaseOrder.status == "ordered")
        ) or 0
        comp_logs = list(db.scalars(select(UtilityComplianceLog)).all())
        excursions = [c for c in comp_logs if c.status == "excursion"]

        if excursions and (policy.can_manage_facility_compliance or policy.can_view_audit_logs):
            alerts.append(
                {
                    "id": "alert-compliance-excursion",
                    "severity": "critical",
                    "module": "Module 5: Operations",
                    "title": f"{len(excursions)} utility/cold-chain compliance excursion(s) logged",
                    "href": "/operations",
                }
            )
        if low_stock and policy.can_manage_inventory:
            alerts.append(
                {
                    "id": "alert-low-stock",
                    "severity": "warning",
                    "module": "Module 5: Operations",
                    "title": f"{len(low_stock)} supply SKU(s) at or below par level ({open_pos} open POs)",
                    "href": "/operations",
                }
            )

        mod5 = {
            "authorized": True,
            "beds_total": len(beds),
            "beds_available": sum(1 for b in beds if b.status == "available"),
            "beds_occupied": sum(1 for b in beds if b.status == "occupied"),
            "beds_cleaning": sum(1 for b in beds if b.status.startswith("cleaning")),
            "evs_pending_tasks": evs_pending,
            "inventory_below_par": len(low_stock),
            "open_purchase_orders": open_pos,
            "compliance_excursions": len(excursions),
            "compliance_total_logs": len(comp_logs),
        }
    else:
        mod5 = {"authorized": False, "required_permission": "can_manage_inventory / can_manage_bed_discharge"}

    # Live n8n Automation Telemetry
    if policy.can_view_audit_logs or role in {"facility_admin", "super_admin", "physician"}:
        recent_events = list(
            db.scalars(
                select(WorkflowEvent).order_by(WorkflowEvent.created_at.desc()).limit(12)
            ).all()
        )
        total_events = db.scalar(select(func.count(WorkflowEvent.id))) or 0
        dispatched_count = (
            db.scalar(
                select(func.count(WorkflowEvent.id)).where(
                    WorkflowEvent.delivery_status.in_(["dispatched", "callback_received"])
                )
            )
            or 0
        )
        n8n_telemetry = {
            "authorized": True,
            "total_events": total_events,
            "dispatched_or_callback": dispatched_count,
            "recent_events": [
                {
                    "id": str(ev.id),
                    "module": ev.module,
                    "event_type": ev.event_type,
                    "delivery_status": ev.delivery_status,
                    "created_at": ev.created_at.isoformat(),
                }
                for ev in recent_events
            ],
        }
    else:
        n8n_telemetry = {"authorized": False, "required_permission": "can_view_audit_logs"}

    severity_rank = {"critical": 0, "warning": 1, "info": 2}
    alerts.sort(key=lambda a: severity_rank.get(a["severity"], 9))

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "viewer": {
            "full_name": auth.user.full_name,
            "role": auth.user.role,
            "display_name": policy.display_name,
            "authority_level": policy.authority_level,
        },
        "alerts": alerts,
        "modules": {
            "intake": mod1,
            "scheduling": mod2,
            "billing": mod3,
            "clinical": mod4,
            "operations": mod5,
        },
        "n8n_telemetry": n8n_telemetry,
    }
