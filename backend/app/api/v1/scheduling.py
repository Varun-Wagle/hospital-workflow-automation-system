from datetime import date, datetime, timedelta, timezone
import math
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import AuthContext, get_current_auth, require_permission
from app.core.config import settings
from app.core.database import get_db
from app.models.intake import WorkflowEvent
from app.models.scheduling import (
    Appointment,
    ShiftSwapRequest,
    StaffMember,
    StaffShift,
    VolumeForecast,
    WaitlistEntry,
)
from app.schemas.intake import WorkflowEventOut
from app.schemas.scheduling import (
    AppointmentCreate,
    AppointmentOut,
    InboundReplyRequest,
    InboundReplyResult,
    RosterGenerateRequest,
    RosterGenerateResponse,
    SendReminderRequest,
    ShiftSwapCreate,
    ShiftSwapOut,
    ShiftSwapReview,
    StaffMemberOut,
    StaffShiftOut,
    VolumeForecastIn,
    VolumeForecastOut,
    WaitlistCreate,
    WaitlistOut,
)
from app.services.n8n_client import dispatch_n8n_event
from app.services.scheduling_engine import (
    evaluate_swap_eligibility,
    generate_confirmation_code,
    generate_dynamic_roster,
    get_staff_weekly_hours,
    process_inbound_reply,
    send_appointment_reminder,
)


router = APIRouter(prefix="/scheduling", tags=["Module 2: Appointment & Staff Scheduling"])


def _serialize_shift(db: Session, shift: StaffShift) -> StaffShiftOut:
    staff = shift.staff_member or db.get(StaffMember, shift.staff_member_id)
    return StaffShiftOut(
        id=shift.id,
        staff_member_id=shift.staff_member_id,
        staff_name=staff.full_name if staff else "Unassigned",
        staff_role=staff.staff_role if staff else "",
        staff_certifications=staff.certifications if staff else [],
        department=shift.department,
        shift_date=shift.shift_date,
        shift_window=shift.shift_window,
        start_time=shift.start_time,
        end_time=shift.end_time,
        hours=shift.hours,
        status=shift.status,
        generated_by_rule=shift.generated_by_rule,
        notes=shift.notes,
    )


def _serialize_swap(db: Session, swap: ShiftSwapRequest) -> ShiftSwapOut:
    shift = swap.shift or db.get(StaffShift, swap.shift_id)
    req_staff = db.get(StaffMember, swap.requesting_staff_id)
    tgt_staff = db.get(StaffMember, swap.target_staff_id) if swap.target_staff_id else None
    return ShiftSwapOut(
        id=swap.id,
        shift_id=swap.shift_id,
        requesting_staff_id=swap.requesting_staff_id,
        requesting_staff_name=req_staff.full_name if req_staff else "",
        target_staff_id=swap.target_staff_id,
        target_staff_name=tgt_staff.full_name if tgt_staff else "",
        department=shift.department if shift else "",
        shift_date=shift.shift_date if shift else None,
        shift_window=shift.shift_window if shift else "",
        reason=swap.reason,
        eligibility_check=swap.eligibility_check,
        status=swap.status,
        reviewed_at=swap.reviewed_at,
        review_notes=swap.review_notes,
        created_at=swap.created_at,
    )


@router.get("/appointments", response_model=List[AppointmentOut])
def list_appointments(
    department: str | None = None,
    status_filter: str | None = None,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(get_current_auth),
):
    stmt = (
        select(Appointment)
        .options(selectinload(Appointment.messages))
        .order_by(Appointment.scheduled_start.asc())
    )
    if department:
        stmt = stmt.where(Appointment.department == department)
    if status_filter:
        stmt = stmt.where(Appointment.status == status_filter)

    appointments = list(db.scalars(stmt).all())
    if auth.user.role == "patient":
        appointments = [a for a in appointments if a.patient_email == auth.user.email]

    if not auth.policy.can_view_demographics:
        for appt in appointments:
            appt.patient_phone = "[RESTRICTED]"
            appt.patient_email = "[RESTRICTED]"
    return appointments


@router.post("/appointments", response_model=AppointmentOut, status_code=status.HTTP_201_CREATED)
def create_appointment(
    payload: AppointmentCreate,
    db: Session = Depends(get_db),
    _: AuthContext = Depends(require_permission("can_manage_appointments")),
):
    appt = Appointment(
        **payload.model_dump(),
        status="scheduled",
        confirmation_code=generate_confirmation_code(),
    )
    db.add(appt)
    db.flush()

    dispatch_n8n_event(
        db=db,
        module="appointment_scheduling",
        event_type="scheduling.appointment_created",
        patient_id=appt.patient_id,
        payload={
            "appointment_id": str(appt.id),
            "confirmation_code": appt.confirmation_code,
            "patient_name": appt.patient_name,
            "department": appt.department,
            "scheduled_start": appt.scheduled_start.isoformat(),
        },
    )
    db.commit()
    db.refresh(appt)
    return appt


@router.post("/appointments/{appointment_id}/send-reminder", response_model=AppointmentOut)
def trigger_appointment_reminder(
    appointment_id: UUID,
    payload: SendReminderRequest,
    db: Session = Depends(get_db),
    _: AuthContext = Depends(require_permission("can_manage_appointments")),
):
    appt = db.scalar(
        select(Appointment)
        .where(Appointment.id == appointment_id)
        .options(selectinload(Appointment.messages))
    )
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if appt.status == "cancelled":
        raise HTTPException(status_code=400, detail="Cannot remind a cancelled appointment")

    send_appointment_reminder(db, appt, payload.channel, payload.custom_message)
    db.commit()
    db.refresh(appt)
    return appt


@router.post("/appointments/inbound-reply", response_model=InboundReplyResult)
def handle_patient_inbound_reply(
    payload: InboundReplyRequest,
    db: Session = Depends(get_db),
):
    """Two-way SMS/WhatsApp reply handler (webhook or UI simulator). Auto-backfills waitlist on CANCEL."""
    appt: Appointment | None = None
    if payload.appointment_id:
        appt = db.scalar(
            select(Appointment)
            .where(Appointment.id == payload.appointment_id)
            .options(selectinload(Appointment.messages))
        )
    elif payload.confirmation_code:
        appt = db.scalar(
            select(Appointment)
            .where(Appointment.confirmation_code == payload.confirmation_code.strip().upper())
            .options(selectinload(Appointment.messages))
        )
    elif payload.patient_phone:
        appt = db.scalar(
            select(Appointment)
            .where(
                Appointment.patient_phone == payload.patient_phone.strip(),
                Appointment.status.in_(["scheduled", "reminded", "confirmed"]),
            )
            .order_by(Appointment.scheduled_start.asc())
            .options(selectinload(Appointment.messages))
        )

    if not appt:
        raise HTTPException(status_code=404, detail="Matching active appointment not found")

    result = process_inbound_reply(db, appt, payload.channel, payload.message_body)
    db.commit()
    db.refresh(appt)
    if result["backfilled_appointment"]:
        db.refresh(result["backfilled_appointment"])

    return InboundReplyResult(
        appointment=AppointmentOut.model_validate(appt),
        parsed_intent=result["parsed_intent"],
        reply_message=result["reply_message"],
        backfilled_appointment=(
            AppointmentOut.model_validate(result["backfilled_appointment"])
            if result["backfilled_appointment"]
            else None
        ),
        matched_waitlist_id=result["matched_waitlist_id"],
    )


@router.get("/waitlist", response_model=List[WaitlistOut])
def list_waitlist(
    department: str | None = None,
    db: Session = Depends(get_db),
    _: AuthContext = Depends(get_current_auth),
):
    stmt = select(WaitlistEntry).order_by(
        WaitlistEntry.status.asc(), WaitlistEntry.urgency_score.desc(), WaitlistEntry.created_at.asc()
    )
    if department:
        stmt = stmt.where(WaitlistEntry.department == department)
    return list(db.scalars(stmt).all())


@router.post("/waitlist", response_model=WaitlistOut, status_code=status.HTTP_201_CREATED)
def add_to_waitlist(
    payload: WaitlistCreate,
    db: Session = Depends(get_db),
    _: AuthContext = Depends(require_permission("can_manage_appointments")),
):
    entry = WaitlistEntry(**payload.model_dump(), status="waiting")
    db.add(entry)
    db.flush()

    dispatch_n8n_event(
        db=db,
        module="appointment_scheduling",
        event_type="scheduling.waitlist_added",
        patient_id=entry.patient_id,
        payload={
            "waitlist_id": str(entry.id),
            "patient_name": entry.patient_name,
            "department": entry.department,
            "urgency_score": entry.urgency_score,
        },
    )
    db.commit()
    db.refresh(entry)
    return entry


@router.get("/staff", response_model=List[StaffMemberOut])
def list_staff(
    department: str | None = None,
    reference_date: date | None = None,
    db: Session = Depends(get_db),
    _: AuthContext = Depends(get_current_auth),
):
    stmt = select(StaffMember).where(StaffMember.is_active.is_(True)).order_by(StaffMember.full_name.asc())
    if department:
        stmt = stmt.where(StaffMember.department == department)
    staff_list = list(db.scalars(stmt).all())
    ref = reference_date or datetime.now(timezone.utc).date()

    out: List[StaffMemberOut] = []
    for st in staff_list:
        out.append(
            StaffMemberOut(
                id=st.id,
                full_name=st.full_name,
                staff_role=st.staff_role,
                department=st.department,
                certifications=st.certifications,
                max_weekly_hours=st.max_weekly_hours,
                hourly_rate=st.hourly_rate,
                is_active=st.is_active,
                assigned_weekly_hours=get_staff_weekly_hours(db, st.id, ref),
            )
        )
    return out


@router.get("/forecasts", response_model=List[VolumeForecastOut])
def list_forecasts(
    department: str | None = None,
    db: Session = Depends(get_db),
    _: AuthContext = Depends(get_current_auth),
):
    stmt = select(VolumeForecast).order_by(
        VolumeForecast.forecast_date.asc(), VolumeForecast.shift_window.asc()
    )
    if department:
        stmt = stmt.where(VolumeForecast.department == department)
    return list(db.scalars(stmt).all())


@router.post("/forecasts", response_model=VolumeForecastOut, status_code=status.HTTP_201_CREATED)
def upsert_forecast(
    payload: VolumeForecastIn,
    db: Session = Depends(get_db),
    _: AuthContext = Depends(require_permission("can_manage_roster")),
):
    req_docs = max(1, math.ceil(payload.predicted_patients / 12))
    req_nurses = max(1, math.ceil(payload.predicted_patients / 6))

    existing = db.scalar(
        select(VolumeForecast).where(
            VolumeForecast.department == payload.department,
            VolumeForecast.forecast_date == payload.forecast_date,
            VolumeForecast.shift_window == payload.shift_window,
        )
    )
    if existing:
        existing.predicted_patients = payload.predicted_patients
        existing.required_physicians = req_docs
        existing.required_nurses = req_nurses
        existing.required_certifications = payload.required_certifications
        fc = existing
    else:
        fc = VolumeForecast(
            department=payload.department,
            forecast_date=payload.forecast_date,
            shift_window=payload.shift_window,
            predicted_patients=payload.predicted_patients,
            required_physicians=req_docs,
            required_nurses=req_nurses,
            required_certifications=payload.required_certifications,
        )
        db.add(fc)

    db.commit()
    db.refresh(fc)
    return fc


@router.get("/shifts", response_model=List[StaffShiftOut])
def list_shifts(
    department: str | None = None,
    db: Session = Depends(get_db),
    _: AuthContext = Depends(get_current_auth),
):
    stmt = (
        select(StaffShift)
        .options(selectinload(StaffShift.staff_member))
        .order_by(StaffShift.shift_date.asc(), StaffShift.start_time.asc())
    )
    if department:
        stmt = stmt.where(StaffShift.department == department)
    shifts = list(db.scalars(stmt).all())
    return [_serialize_shift(db, s) for s in shifts]


@router.post("/roster/generate", response_model=RosterGenerateResponse)
def run_dynamic_roster_generator(
    payload: RosterGenerateRequest,
    db: Session = Depends(get_db),
    _: AuthContext = Depends(require_permission("can_manage_roster")),
):
    result = generate_dynamic_roster(db, payload.department, payload.start_date, payload.days)
    db.commit()
    return RosterGenerateResponse(
        department=payload.department,
        created_shifts=[_serialize_shift(db, s) for s in result["created_shifts"]],
        unfilled_gaps=result["unfilled_gaps"],
    )


@router.get("/shift-swaps", response_model=List[ShiftSwapOut])
def list_shift_swaps(
    db: Session = Depends(get_db),
    _: AuthContext = Depends(get_current_auth),
):
    swaps = list(
        db.scalars(
            select(ShiftSwapRequest)
            .options(selectinload(ShiftSwapRequest.shift))
            .order_by(ShiftSwapRequest.created_at.desc())
        )
    )
    return [_serialize_swap(db, sw) for sw in swaps]


@router.post("/shift-swaps", response_model=ShiftSwapOut, status_code=status.HTTP_201_CREATED)
def create_shift_swap_request(
    payload: ShiftSwapCreate,
    db: Session = Depends(get_db),
    _: AuthContext = Depends(get_current_auth),
):
    shift = db.get(StaffShift, payload.shift_id)
    if not shift:
        raise HTTPException(status_code=404, detail="Shift not found")
    requester = db.get(StaffMember, shift.staff_member_id)
    target = db.get(StaffMember, payload.target_staff_id)
    if not requester or not target:
        raise HTTPException(status_code=404, detail="Staff member not found")
    if requester.id == target.id:
        raise HTTPException(status_code=400, detail="Cannot swap a shift with the same clinician")

    eligibility = evaluate_swap_eligibility(db, shift, requester, target)
    swap_status = "pending_approval" if eligibility["eligible"] else "auto_rejected"
    if swap_status == "pending_approval":
        shift.status = "swap_pending"
        db.add(shift)

    swap = ShiftSwapRequest(
        shift_id=shift.id,
        requesting_staff_id=requester.id,
        target_staff_id=target.id,
        reason=payload.reason,
        eligibility_check=eligibility,
        status=swap_status,
    )
    db.add(swap)
    db.flush()

    dispatch_n8n_event(
        db=db,
        module="appointment_scheduling",
        event_type="scheduling.shift_swap_requested",
        payload={
            "swap_id": str(swap.id),
            "shift_id": str(shift.id),
            "department": shift.department,
            "shift_date": shift.shift_date.isoformat(),
            "shift_window": shift.shift_window,
            "requesting_staff": requester.full_name,
            "target_staff": target.full_name,
            "eligibility": eligibility,
            "status": swap_status,
        },
    )
    db.commit()
    db.refresh(swap)
    return _serialize_swap(db, swap)


@router.post("/shift-swaps/{swap_id}/review", response_model=ShiftSwapOut)
def review_shift_swap(
    swap_id: UUID,
    payload: ShiftSwapReview,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_permission("can_approve_shift_swaps")),
):
    swap = db.get(ShiftSwapRequest, swap_id)
    if not swap:
        raise HTTPException(status_code=404, detail="Shift swap request not found")
    if swap.status != "pending_approval":
        raise HTTPException(status_code=400, detail=f"Swap is already '{swap.status}'")

    shift = db.get(StaffShift, swap.shift_id)
    if not shift:
        raise HTTPException(status_code=404, detail="Associated shift not found")

    now = datetime.now(timezone.utc)
    swap.status = payload.decision
    swap.reviewed_by_user_id = auth.user.id
    swap.reviewed_at = now
    swap.review_notes = payload.review_notes

    if payload.decision == "approved" and swap.target_staff_id:
        shift.staff_member_id = swap.target_staff_id
        shift.status = "swapped"
        shift.notes = f"Swapped via approval by {auth.user.full_name}"
    else:
        shift.status = "scheduled"

    db.add(shift)
    db.add(swap)
    db.flush()

    dispatch_n8n_event(
        db=db,
        module="appointment_scheduling",
        event_type=f"scheduling.shift_swap_{payload.decision}",
        payload={
            "swap_id": str(swap.id),
            "shift_id": str(shift.id),
            "decision": payload.decision,
            "reviewed_by": auth.user.full_name,
        },
    )
    db.commit()
    db.refresh(swap)
    return _serialize_swap(db, swap)


@router.get("/workflow-events", response_model=List[WorkflowEventOut])
def list_scheduling_events(
    limit: int = 30,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(get_current_auth),
):
    if not (
        auth.policy.can_view_audit_logs
        or auth.policy.can_manage_appointments
        or auth.policy.can_manage_roster
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Role lacks permission to view scheduling workflow events",
        )
    stmt = (
        select(WorkflowEvent)
        .where(WorkflowEvent.module == "appointment_scheduling")
        .order_by(WorkflowEvent.created_at.desc())
        .limit(min(limit, 200))
    )
    return list(db.scalars(stmt).all())


@router.post("/n8n/callback", status_code=status.HTTP_202_ACCEPTED)
def receive_scheduling_n8n_callback(
    payload: dict,
    x_hospital_webhook_secret: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    if x_hospital_webhook_secret != settings.N8N_WEBHOOK_SECRET:
        raise HTTPException(status_code=401, detail="Invalid webhook secret")

    event = WorkflowEvent(
        module="appointment_scheduling",
        event_type=f"n8n.callback.{payload.get('event_type', 'ack')}",
        payload=payload,
        target_url="/api/v1/scheduling/n8n/callback",
        delivery_status="callback_received",
        http_status=202,
        response_body=str(payload.get("message", "Scheduling n8n callback recorded")),
    )
    db.add(event)
    db.commit()
    return {"status": "accepted", "event_id": str(event.id)}
